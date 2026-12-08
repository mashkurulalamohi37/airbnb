import uuid

from platform_common.events import Consumer
from sqlalchemy import select

from .models import PaymentIntent
from .routes import refund

_app = None  # set at startup so handlers can reach the provider


async def _intent(session, booking_id) -> PaymentIntent | None:
    return (await session.execute(select(PaymentIntent).where(PaymentIntent.booking_id == uuid.UUID(booking_id))
                                  .with_for_update())).scalar_one_or_none()


async def on_booking_cancelled(session, event):
    d = event["data"]
    i = await _intent(session, d["booking_id"])
    if i and d.get("refund_amount", 0) > 0:
        await refund(session, _app, i, d["refund_amount"], f"cancel:{event['id']}", "Booking cancelled")


async def on_confirmation_failed(session, event):
    d = event["data"]
    i = await _intent(session, d["booking_id"])
    if i:
        await refund(session, _app, i, i.amount, f"failed:{event['id']}", d.get("reason", "Booking could not be confirmed"))


CONSUMERS = [
    Consumer("booking-cancellations", ["booking.cancelled"], on_booking_cancelled),
    Consumer("booking-failures", ["booking.confirmation_failed"], on_confirmation_failed),
]
