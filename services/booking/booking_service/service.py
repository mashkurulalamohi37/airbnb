"""Booking state machine and inventory operations, shared by routes, consumers and jobs."""
import uuid
from datetime import date, timedelta

from platform_common.db import short_code, utcnow
from platform_common.errors import Conflict, DomainError, NotFound
from platform_common.events import emit
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from .models import BookableListing, Booking, BookingEvent, CalendarBlock, InventoryNight, SeasonalRate
from .pricing import Quote, build_quote, nights_between

SOURCE = "booking"

TRANSITIONS = {
    "held": {"confirmed", "expired", "cancelled"},
    "confirmed": {"checked_in", "cancelled", "no_show"},
    "checked_in": {"completed"},
}


def booking_event_data(b: Booking) -> dict:
    return {
        "booking_id": b.id, "code": b.code, "tenant_id": b.tenant_id, "listing_id": b.listing_id,
        "listing_title": b.listing_title, "guest_id": b.guest_id, "guest_email": b.guest_email,
        "guest_name": b.guest_name, "check_in": b.check_in, "check_out": b.check_out, "guests": b.guests,
        "status": b.status, "total": b.total, "currency": b.currency, "refund_amount": b.refund_amount,
        "payment_intent_id": b.payment_intent_id, "service_fee": b.service_fee,
    }


def transition(session: AsyncSession, b: Booking, to: str, actor_id=None, note: str = "") -> None:
    if to not in TRANSITIONS.get(b.status, set()):
        raise Conflict(f"A {b.status} booking cannot become {to}")
    session.add(BookingEvent(booking_id=b.id, from_status=b.status, to_status=to, actor_id=actor_id, note=note))
    b.status = to
    emit(session, f"booking.{to}", booking_event_data(b), SOURCE)


async def get_listing(session: AsyncSession, listing_id: uuid.UUID, must_be_bookable: bool = True) -> BookableListing:
    l = await session.get(BookableListing, listing_id)
    if not l or (must_be_bookable and l.status != "published"):
        raise NotFound("This place is not accepting bookings")
    return l


async def seasonal_for(session, listing_id, start: date, end: date) -> list[SeasonalRate]:
    q = select(SeasonalRate).where(SeasonalRate.listing_id == listing_id, SeasonalRate.start_date < end,
                                   SeasonalRate.end_date > start).order_by(SeasonalRate.created_at.desc())
    return list((await session.execute(q)).scalars().all())


async def occupied_nights(session, listing_ids: list[uuid.UUID], start: date, end: date) -> list[InventoryNight]:
    if not listing_ids:
        return []
    return list((await session.execute(select(InventoryNight).where(
        InventoryNight.listing_id.in_(listing_ids), InventoryNight.night >= start, InventoryNight.night < end))).scalars().all())


def check_stay_rules(l: BookableListing, check_in: date, check_out: date, guests: int, settings) -> None:
    today = utcnow().date()
    if check_in < today:
        raise DomainError("Check-in date is in the past")
    if (check_in - today).days > settings.max_advance_days:
        raise DomainError("That date is too far ahead to book")
    n = (check_out - check_in).days
    if n < l.min_nights:
        raise DomainError(f"This place has a {l.min_nights}-night minimum", code="min_nights")
    if n > l.max_nights:
        raise DomainError(f"This place allows at most {l.max_nights} nights", code="max_nights")
    if guests > l.max_guests:
        raise DomainError(f"This place fits up to {l.max_guests} guests", code="too_many_guests")


async def quote(session, l: BookableListing, check_in: date, check_out: date, settings) -> Quote:
    seasonal = await seasonal_for(session, l.listing_id, check_in, check_out)
    return build_quote(l, check_in, check_out, seasonal, settings.guest_service_fee_pct, settings.tax_pct)


async def hold(session: AsyncSession, l: BookableListing, principal, check_in, check_out, guests, special_requests, settings) -> Booking:
    check_stay_rules(l, check_in, check_out, guests, settings)
    await expire_holds(session, l.listing_id)  # free nights from abandoned checkouts first
    q = await quote(session, l, check_in, check_out, settings)
    b = Booking(
        id=uuid.uuid4(), code=short_code("N"), tenant_id=l.tenant_id, listing_id=l.listing_id, listing_title=l.title,
        guest_id=principal.user_id, guest_email=principal.email, guest_name=principal.name, check_in=check_in,
        check_out=check_out, guests=guests, status="held", currency=q.currency, nightly=q.nightly, subtotal=q.subtotal,
        discount=q.discount, cleaning_fee=q.cleaning_fee, service_fee=q.service_fee, taxes=q.taxes, total=q.total,
        cancellation_policy=l.cancellation_policy, special_requests=special_requests,
        hold_expires_at=utcnow() + timedelta(minutes=settings.hold_minutes),
    )
    session.add(b)
    session.add_all(InventoryNight(listing_id=l.listing_id, night=n, booking_id=b.id) for n in nights_between(check_in, check_out))
    session.add(BookingEvent(booking_id=b.id, from_status=None, to_status="held", actor_id=principal.user_id))
    emit(session, "booking.held", booking_event_data(b), SOURCE)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise Conflict("Some of those nights were just taken. Please pick other dates.", code="dates_unavailable")
    return b


async def release_nights(session, booking_id: uuid.UUID) -> None:
    await session.execute(delete(InventoryNight).where(InventoryNight.booking_id == booking_id))


async def block_dates(session, l: BookableListing, block: CalendarBlock) -> None:
    session.add(block)
    await session.flush()
    session.add_all(InventoryNight(listing_id=l.listing_id, night=n, block_id=block.id)
                    for n in nights_between(block.start_date, block.end_date))
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise Conflict("Some of those nights are already booked or blocked", code="dates_unavailable")


async def expire_holds(session: AsyncSession, listing_id: uuid.UUID | None = None) -> int:
    q = select(Booking).where(Booking.status == "held", Booking.hold_expires_at < utcnow())
    if listing_id:
        q = q.where(Booking.listing_id == listing_id)
    rows = (await session.execute(q.with_for_update(skip_locked=True))).scalars().all()
    for b in rows:
        transition(session, b, "expired", note="Payment not completed in time")
        await release_nights(session, b.id)
    await session.commit()
    return len(rows)
