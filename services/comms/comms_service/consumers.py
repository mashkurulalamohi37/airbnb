import uuid

from platform_common.db import utcnow
from platform_common.events import Consumer
from sqlalchemy import select

from .models import Conversation, EmailMessage, Message, Notification
from .templates import money, render

_settings = None  # set at startup


def _urls() -> dict:
    return {"marketplace_url": _settings.marketplace_url, "workspace_url": _settings.workspace_url}


def queue_email(session, to: str, template: str, /, **ctx) -> None:
    subject, body = render(template, **(ctx | _urls()))
    session.add(EmailMessage(to=to, subject=subject, body=body, template=template))


async def on_user_registered(session, event):
    d = event["data"]
    queue_email(session, d["email"], "welcome", full_name=d.get("full_name") or "there")


async def on_tenant_created(session, event):
    d = event["data"]
    if d.get("owner_email"):
        queue_email(session, d["owner_email"], "tenant_welcome", **d)


async def on_booking_confirmed(session, event):
    d = event["data"]
    ctx = d | {"total_fmt": money(d["total"], d["currency"]), "guest_name": d.get("guest_name") or "there"}
    queue_email(session, d["guest_email"], "booking_confirmed", **ctx)
    session.add(Notification(user_id=uuid.UUID(d["guest_id"]), kind="booking_confirmed", title=f"Booking {d['code']} confirmed",
                             body=f"{d['listing_title']}, {d['check_in']} to {d['check_out']}", link=f"/trips/{d['booking_id']}"))
    session.add(Notification(tenant_id=uuid.UUID(d["tenant_id"]), kind="new_booking", title=f"New booking {d['code']}",
                             body=f"{d.get('guest_name') or 'A guest'} booked {d['listing_title']} for {d['check_in']}",
                             link=f"/reservations/{d['booking_id']}"))
    # every confirmed booking gets a guest-host conversation
    exists = (await session.execute(select(Conversation).where(Conversation.booking_id == uuid.UUID(d["booking_id"])))).scalar_one_or_none()
    if not exists:
        conv = Conversation(id=uuid.uuid4(), booking_id=uuid.UUID(d["booking_id"]), booking_code=d["code"],
                            tenant_id=uuid.UUID(d["tenant_id"]), guest_id=uuid.UUID(d["guest_id"]),
                            guest_name=d.get("guest_name") or "", listing_title=d["listing_title"])
        session.add(conv)
        session.add(Message(conversation_id=conv.id, sender_role="system",
                            body=f"Booking {d['code']} confirmed for {d['check_in']} to {d['check_out']}."))


async def on_booking_cancelled(session, event):
    d = event["data"]
    ctx = d | {"refund_fmt": money(d.get("refund_amount", 0), d["currency"])}
    queue_email(session, d["guest_email"], "booking_cancelled", **ctx)
    session.add(Notification(user_id=uuid.UUID(d["guest_id"]), kind="booking_cancelled", title=f"Booking {d['code']} cancelled",
                             body=f"Refund: {ctx['refund_fmt']}", link=f"/trips/{d['booking_id']}"))
    session.add(Notification(tenant_id=uuid.UUID(d["tenant_id"]), kind="booking_cancelled", title=f"Booking {d['code']} cancelled",
                             body=f"{d['listing_title']}, {d['check_in']} to {d['check_out']}", link=f"/reservations/{d['booking_id']}"))
    conv = (await session.execute(select(Conversation).where(Conversation.booking_id == uuid.UUID(d["booking_id"])))).scalar_one_or_none()
    if conv:
        session.add(Message(conversation_id=conv.id, sender_role="system", body=f"Booking {d['code']} was cancelled."))
        conv.last_message_at = utcnow()


async def on_payment_failed(session, event):
    d = event["data"]
    session.add(Notification(user_id=uuid.UUID(d["guest_id"]), kind="payment_failed", title="Payment didn't go through",
                             body=d.get("reason") or "Try another card before your hold expires.", link=f"/checkout/{d['booking_id']}"))


async def on_payment_refunded(session, event):
    d = event["data"]
    queue_email(session, d["guest_email"], "payment_refunded", **(d | {"refund_fmt": money(d["refund_amount"], d["currency"])}))


async def on_payout_paid(session, event):
    d = event["data"]
    session.add(Notification(tenant_id=uuid.UUID(d["tenant_id"]), kind="payout_paid", title="Payout sent",
                             body=f"{money(d['amount'], d['currency'])} is on its way to your bank.", link="/earnings"))


CONSUMERS = [
    Consumer("users", ["user.registered"], on_user_registered),
    Consumer("tenants", ["tenant.created"], on_tenant_created),
    Consumer("booking-confirmed", ["booking.confirmed"], on_booking_confirmed),
    Consumer("booking-cancelled", ["booking.cancelled"], on_booking_cancelled),
    Consumer("payment-failed", ["payment.failed"], on_payment_failed),
    Consumer("payment-refunded", ["payment.refunded"], on_payment_refunded),
    Consumer("payouts", ["payout.paid"], on_payout_paid),
]
