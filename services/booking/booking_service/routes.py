import uuid
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query, Request
from platform_common.app_factory import Session
from platform_common.db import utcnow
from platform_common.errors import DomainError, Forbidden, NotFound
from platform_common.security import HOST_MANAGE_ROLES, CurrentPrincipal, Principal, require_internal, require_tenant_role
from sqlalchemy import and_, delete, func, select

from . import service as svc
from .models import ACTIVE_STATUSES, BookableListing, Booking, CalendarBlock, InventoryNight, SeasonalRate
from .pricing import nightly_price, nights_between, refund_for_cancellation
from .schemas import (
    AvailabilityIn,
    BlockIn,
    BlockOut,
    BookingIn,
    BookingOut,
    CalendarDay,
    CancelIn,
    CancelPreview,
    PricingIn,
    PricingOut,
    QuoteOut,
    SeasonalRateIn,
    SeasonalRateOut,
    StayIn,
)

router = APIRouter()
host_reader = require_tenant_role()
host_writer = require_tenant_role(*HOST_MANAGE_ROLES)
front_desk = require_tenant_role(*HOST_MANAGE_ROLES, "front_desk")


def settings(request: Request):
    return request.app.state.settings


# ---------- guest ----------

@router.post("/quotes", response_model=QuoteOut, tags=["guest"])
async def get_quote(body: StayIn, request: Request, session: Session):
    l = await svc.get_listing(session, body.listing_id)
    svc.check_stay_rules(l, body.check_in, body.check_out, body.guests, settings(request))
    q = await svc.quote(session, l, body.check_in, body.check_out, settings(request))
    await svc.expire_holds(session, l.listing_id)
    busy = await svc.occupied_nights(session, [l.listing_id], body.check_in, body.check_out)
    return QuoteOut(**body.model_dump(), available=not busy, cancellation_policy=l.cancellation_policy, **q.__dict__)


@router.get("/listings/{listing_id}/availability", tags=["guest"])
async def public_availability(listing_id: uuid.UUID, session: Session, start: date | None = None,
                              end: date | None = None):
    l = await svc.get_listing(session, listing_id)
    start = start or utcnow().date()
    end = end or start + timedelta(days=90)
    if (end - start).days > 400:
        raise DomainError("Range too long")
    busy = await svc.occupied_nights(session, [listing_id], start, end)
    return {"listing_id": listing_id, "unavailable": sorted(n.night for n in busy), "min_nights": l.min_nights,
            "max_nights": l.max_nights, "max_guests": l.max_guests, "currency": l.currency}


@router.post("/bookings", response_model=BookingOut, status_code=201, tags=["guest"])
async def create_booking(body: BookingIn, p: CurrentPrincipal, request: Request, session: Session):
    l = await svc.get_listing(session, body.listing_id)
    return await svc.hold(session, l, p, body.check_in, body.check_out, body.guests, body.special_requests, settings(request))


@router.get("/me/bookings", response_model=list[BookingOut], tags=["guest"])
async def my_bookings(p: CurrentPrincipal, session: Session, scope: str = Query(default="all", pattern="^(all|upcoming|past)$")):
    q = select(Booking).where(Booking.guest_id == p.user_id, Booking.status != "expired")
    today = utcnow().date()
    if scope == "upcoming":
        q = q.where(Booking.check_out >= today, Booking.status.in_(ACTIVE_STATUSES))
    elif scope == "past":
        q = q.where((Booking.check_out < today) | Booking.status.in_(("cancelled", "completed", "no_show")))
    return (await session.execute(q.order_by(Booking.check_in.desc()))).scalars().all()


async def _visible_booking(session, p: Principal, booking_id: uuid.UUID) -> Booking:
    b = await session.get(Booking, booking_id)
    if not b or not (b.guest_id == p.user_id or b.tenant_id == p.tenant_id or p.is_platform_admin):
        raise NotFound("Booking not found")
    return b


@router.get("/bookings/{booking_id}", response_model=BookingOut, tags=["guest"])
async def get_booking(booking_id: uuid.UUID, p: CurrentPrincipal, session: Session):
    return await _visible_booking(session, p, booking_id)


@router.get("/bookings/{booking_id}/cancellation", response_model=CancelPreview, tags=["guest"])
async def cancellation_preview(booking_id: uuid.UUID, p: CurrentPrincipal, session: Session):
    b = await _visible_booking(session, p, booking_id)
    by = "guest" if b.guest_id == p.user_id else "host"
    amount, why = refund_for_cancellation(b, utcnow().date(), by)
    return CancelPreview(refund_amount=amount, explanation=why)


async def _cancel(session, b: Booking, p: Principal, by: str, reason: str) -> Booking:
    if b.status not in ("held", "confirmed"):
        raise DomainError(f"A {b.status} booking cannot be cancelled")
    amount, why = refund_for_cancellation(b, utcnow().date(), by)
    b.refund_amount, b.cancelled_at, b.cancelled_by, b.cancel_reason = amount, utcnow(), by, reason
    svc.transition(session, b, "cancelled", p.user_id, why)
    await svc.release_nights(session, b.id)
    await session.commit()
    return b


@router.post("/bookings/{booking_id}/cancel", response_model=BookingOut, tags=["guest"])
async def guest_cancel(booking_id: uuid.UUID, body: CancelIn, p: CurrentPrincipal, session: Session):
    b = await session.get(Booking, booking_id)
    if not b or b.guest_id != p.user_id:
        raise NotFound("Booking not found")
    return await _cancel(session, b, p, "guest", body.reason)


# ---------- host ----------

async def _host_booking(session, p: Principal, booking_id) -> Booking:
    b = await session.get(Booking, booking_id)
    if not b or b.tenant_id != p.tenant_id:
        raise NotFound("Booking not found")
    return b


async def _host_listing(session, p: Principal, listing_id) -> BookableListing:
    l = await session.get(BookableListing, listing_id)
    if not l or l.tenant_id != p.tenant_id:
        raise NotFound("Publish the listing first; its calendar appears once it is live")
    return l


@router.get("/host/bookings", response_model=list[BookingOut], tags=["host"])
async def host_bookings(session: Session, p: Principal = Depends(host_reader), status: str | None = None,
                        listing_id: uuid.UUID | None = None, start: date | None = None, end: date | None = None):
    q = select(Booking).where(Booking.tenant_id == p.tenant_id, Booking.status != "expired")
    if status:
        q = q.where(Booking.status == status)
    if listing_id:
        q = q.where(Booking.listing_id == listing_id)
    if start:
        q = q.where(Booking.check_out >= start)
    if end:
        q = q.where(Booking.check_in <= end)
    return (await session.execute(q.order_by(Booking.check_in))).scalars().all()


@router.get("/host/bookings/{booking_id}", response_model=BookingOut, tags=["host"])
async def host_booking(booking_id: uuid.UUID, session: Session, p: Principal = Depends(host_reader)):
    return await _host_booking(session, p, booking_id)


@router.post("/host/bookings/{booking_id}/{action}", response_model=BookingOut, tags=["host"])
async def host_booking_action(booking_id: uuid.UUID, action: str, session: Session, body: CancelIn | None = None,
                              p: Principal = Depends(front_desk)):
    b = await _host_booking(session, p, booking_id)
    if action == "cancel":
        if p.tenant_role not in HOST_MANAGE_ROLES:
            raise Forbidden("Only managers can cancel bookings")
        return await _cancel(session, b, p, "host", body.reason if body else "")
    target = {"check-in": "checked_in", "check-out": "completed", "no-show": "no_show"}.get(action)
    if not target:
        raise NotFound("Unknown action")
    today = utcnow().date()
    if target == "checked_in" and b.check_in > today:
        raise DomainError("Guests can be checked in from the arrival date")
    if target == "no_show" and b.check_in > today:
        raise DomainError("A no-show can be recorded from the arrival date")
    svc.transition(session, b, target, p.user_id)
    if target == "no_show":
        await svc.release_nights(session, b.id)
    await session.commit()
    return b


@router.get("/host/listings/{listing_id}/pricing", response_model=PricingOut, tags=["host"])
async def get_pricing(listing_id: uuid.UUID, session: Session, p: Principal = Depends(host_reader)):
    return await _host_listing(session, p, listing_id)


@router.put("/host/listings/{listing_id}/pricing", response_model=PricingOut, tags=["host"])
async def put_pricing(listing_id: uuid.UUID, body: PricingIn, session: Session, p: Principal = Depends(host_writer)):
    l = await _host_listing(session, p, listing_id)
    if body.min_nights > body.max_nights:
        raise DomainError("Minimum nights cannot exceed maximum nights")
    for k, v in body.model_dump().items():
        setattr(l, k, v)
    await session.commit()
    return l


@router.get("/host/listings/{listing_id}/seasonal-rates", response_model=list[SeasonalRateOut], tags=["host"])
async def list_seasonal(listing_id: uuid.UUID, session: Session, p: Principal = Depends(host_reader)):
    await _host_listing(session, p, listing_id)
    return (await session.execute(select(SeasonalRate).where(SeasonalRate.listing_id == listing_id)
                                  .order_by(SeasonalRate.start_date))).scalars().all()


@router.post("/host/listings/{listing_id}/seasonal-rates", response_model=SeasonalRateOut, status_code=201, tags=["host"])
async def add_seasonal(listing_id: uuid.UUID, body: SeasonalRateIn, session: Session, p: Principal = Depends(host_writer)):
    await _host_listing(session, p, listing_id)
    r = SeasonalRate(tenant_id=p.tenant_id, listing_id=listing_id, **body.model_dump())
    session.add(r)
    await session.commit()
    return r


@router.delete("/host/seasonal-rates/{rate_id}", status_code=204, tags=["host"])
async def delete_seasonal(rate_id: uuid.UUID, session: Session, p: Principal = Depends(host_writer)):
    r = await session.get(SeasonalRate, rate_id)
    if not r or r.tenant_id != p.tenant_id:
        raise NotFound("Rate not found")
    await session.delete(r)
    await session.commit()


@router.get("/host/listings/{listing_id}/blocks", response_model=list[BlockOut], tags=["host"])
async def list_blocks(listing_id: uuid.UUID, session: Session, p: Principal = Depends(host_reader)):
    await _host_listing(session, p, listing_id)
    return (await session.execute(select(CalendarBlock).where(CalendarBlock.listing_id == listing_id)
                                  .order_by(CalendarBlock.start_date))).scalars().all()


@router.post("/host/listings/{listing_id}/blocks", response_model=BlockOut, status_code=201, tags=["host"])
async def add_block(listing_id: uuid.UUID, body: BlockIn, session: Session, p: Principal = Depends(host_writer)):
    l = await _host_listing(session, p, listing_id)
    block = CalendarBlock(id=uuid.uuid4(), tenant_id=p.tenant_id, listing_id=listing_id, **body.model_dump())
    await svc.block_dates(session, l, block)
    return block


@router.delete("/host/blocks/{block_id}", status_code=204, tags=["host"])
async def delete_block(block_id: uuid.UUID, session: Session, p: Principal = Depends(host_writer)):
    block = await session.get(CalendarBlock, block_id)
    if not block or block.tenant_id != p.tenant_id:
        raise NotFound("Block not found")
    await session.execute(delete(InventoryNight).where(InventoryNight.block_id == block_id))
    await session.delete(block)
    await session.commit()


@router.get("/host/listings/{listing_id}/calendar", response_model=list[CalendarDay], tags=["host"])
async def host_calendar(listing_id: uuid.UUID, session: Session, p: Principal = Depends(host_reader),
                        start: date | None = None, days: int = Query(default=42, ge=1, le=400)):
    l = await _host_listing(session, p, listing_id)
    start = start or utcnow().date()
    end = start + timedelta(days=days)
    seasonal = await svc.seasonal_for(session, listing_id, start, end)
    busy = {n.night: n for n in await svc.occupied_nights(session, [listing_id], start, end)}
    booking_ids = {n.booking_id for n in busy.values() if n.booking_id}
    bookings = {b.id: b for b in (await session.execute(select(Booking).where(Booking.id.in_(booking_ids)))).scalars()} if booking_ids else {}
    out = []
    for night in nights_between(start, end):
        n = busy.get(night)
        status, code, block_id = "available", None, None
        if n and n.block_id:
            status, block_id = "blocked", n.block_id
        elif n and n.booking_id:
            b = bookings.get(n.booking_id)
            status, code = ("held" if b and b.status == "held" else "booked"), (b.code if b else None)
        out.append(CalendarDay(date=night, price=nightly_price(l, night, seasonal), status=status, booking_code=code, block_id=block_id))
    return out


@router.get("/host/dashboard", tags=["host"])
async def host_dashboard(session: Session, p: Principal = Depends(host_reader)):
    today = utcnow().date()
    horizon = today + timedelta(days=30)
    listings = (await session.execute(select(BookableListing).where(BookableListing.tenant_id == p.tenant_id,
                                                                    BookableListing.status == "published"))).scalars().all()
    ids = [l.listing_id for l in listings]
    booked_nights = (await session.execute(select(func.count()).select_from(InventoryNight).where(
        InventoryNight.listing_id.in_(ids), InventoryNight.booking_id.is_not(None),
        InventoryNight.night >= today, InventoryNight.night < horizon))).scalar_one() if ids else 0
    month_start = today.replace(day=1)
    confirmed = ("confirmed", "checked_in", "completed")
    revenue = (await session.execute(select(func.coalesce(func.sum(Booking.total - Booking.service_fee - Booking.taxes), 0)).where(
        Booking.tenant_id == p.tenant_id, Booking.status.in_(confirmed), Booking.check_in >= month_start))).scalar_one()
    arrivals = (await session.execute(select(Booking).where(
        Booking.tenant_id == p.tenant_id, Booking.status == "confirmed", Booking.check_in >= today,
        Booking.check_in <= today + timedelta(days=7)).order_by(Booking.check_in))).scalars().all()
    cancellations = (await session.execute(select(func.count()).select_from(Booking).where(
        Booking.tenant_id == p.tenant_id, Booking.status == "cancelled", Booking.cancelled_at >= utcnow() - timedelta(days=30)))).scalar_one()
    return {
        "published_listings": len(listings),
        "occupancy_next_30_days": round(booked_nights / (len(ids) * 30), 3) if ids else 0,
        "revenue_this_month": revenue,
        "currency": listings[0].currency if listings else "USD",
        "upcoming_arrivals": [BookingOut.model_validate(b).model_dump(mode="json") for b in arrivals],
        "cancellations_last_30_days": cancellations,
    }


# ---------- internal ----------

@router.post("/internal/availability", tags=["internal"], dependencies=[Depends(require_internal)])
async def internal_availability(body: AvailabilityIn, session: Session):
    nights = (body.check_out - body.check_in).days
    if nights <= 0:
        raise DomainError("check_out must be after check_in")
    listings = (await session.execute(select(BookableListing).where(
        BookableListing.listing_id.in_(body.listing_ids), BookableListing.status == "published",
        and_(BookableListing.min_nights <= nights, BookableListing.max_nights >= nights)))).scalars().all()
    candidate = [l.listing_id for l in listings]
    busy = {n.listing_id for n in await svc.occupied_nights(session, candidate, body.check_in, body.check_out)}
    return {"available": [str(i) for i in candidate if i not in busy]}


@router.get("/internal/bookings/{booking_id}", response_model=BookingOut, tags=["internal"], dependencies=[Depends(require_internal)])
async def internal_booking(booking_id: uuid.UUID, session: Session):
    b = await session.get(Booking, booking_id)
    if not b:
        raise NotFound("Booking not found")
    return b


@router.get("/admin/bookings/summary", tags=["admin"])
async def admin_summary(p: CurrentPrincipal, session: Session):
    if not p.is_platform_admin:
        raise Forbidden("Platform administrators only")
    rows = (await session.execute(select(Booking.status, Booking.currency, func.count(), func.coalesce(func.sum(Booking.total), 0))
                                  .group_by(Booking.status, Booking.currency))).all()
    gmv = {}
    for status, cur, _, total in rows:
        if status in ("confirmed", "checked_in", "completed"):
            gmv[cur] = gmv.get(cur, 0) + total
    return {"by_status": [{"status": s, "currency": c, "count": n, "total": t} for s, c, n, t in rows], "gmv": gmv}
