import uuid

from platform_common.db import utcnow
from platform_common.events import Consumer, emit
from sqlalchemy import select

from . import service as svc
from .models import BookableListing, Booking

CATALOG_FIELDS = ("tenant_id", "title", "status", "max_guests", "base_price", "cleaning_fee", "currency",
                  "cancellation_policy", "city", "country", "photo_url", "check_in_time", "check_out_time")


async def on_listing(session, event):
    d = event["data"]
    lid = uuid.UUID(d["listing_id"])
    l = await session.get(BookableListing, lid)
    if l is None:
        l = BookableListing(listing_id=lid, min_nights=1, max_nights=30, weekly_discount_pct=0, monthly_discount_pct=0)
        session.add(l)
    for f in CATALOG_FIELDS:
        v = d.get(f)
        setattr(l, f, uuid.UUID(v) if f == "tenant_id" else v)


async def on_payment_succeeded(session, event):
    d = event["data"]
    b = (await session.execute(select(Booking).where(Booking.id == uuid.UUID(d["booking_id"])).with_for_update())).scalar_one_or_none()
    if b is None:
        return
    b.payment_intent_id = uuid.UUID(d["payment_intent_id"])
    if b.status == "held":
        b.confirmed_at = utcnow()
        b.hold_expires_at = None
        svc.transition(session, b, "confirmed", note="Payment received")
    elif b.status != "confirmed":
        # Paid after the hold expired or was cancelled: hand the money back.
        emit(session, "booking.confirmation_failed",
             svc.booking_event_data(b) | {"reason": f"Booking was {b.status} when payment arrived"}, svc.SOURCE)


CONSUMERS = [
    Consumer("listings", ["listing.published", "listing.updated", "listing.paused", "listing.archived"], on_listing),
    Consumer("payments", ["payment.succeeded"], on_payment_succeeded),
]
