import uuid

import pytest
from comms_service.mailer import flush_emails
from comms_service.main import create_app
from comms_service.settings import Settings
from platform_common.events import InMemoryBus
from platform_common.security import Principal, create_access_token
from platform_common.testing import bearer, database_url_for_tests, reset_database, running

S = Settings(database_url=database_url_for_tests("comms"))
TENANT, GUEST = uuid.uuid4(), uuid.uuid4()


def tok(user=GUEST, tenant=None, role=None, admin=False):
    p = Principal(user_id=user, email="x@example.com", tenant_id=tenant, tenant_role=role,
                  platform_role="platform_admin" if admin else "user")
    return bearer(create_access_token(p, S.jwt_secret, S.jwt_issuer, 60))


@pytest.fixture
async def ctx():
    await reset_database(S.database_url)
    app = create_app(S, run_background=False, bus=InMemoryBus())
    async with running(app) as c:
        yield app, c


def booking(**kw):
    return {"booking_id": str(uuid.uuid4()), "code": "NAB12CD34", "tenant_id": str(TENANT), "guest_id": str(GUEST),
            "guest_email": "guest@example.com", "guest_name": "Gina", "listing_title": "Cliff cottage",
            "check_in": "2027-05-01", "check_out": "2027-05-04", "guests": 2, "total": 38800, "currency": "USD",
            "refund_amount": 0} | kw


async def publish(app, type_, data):
    await app.state.bus.publish({"id": str(uuid.uuid4()), "type": type_, "data": data})


async def test_booking_confirmed_creates_email_notifications_and_conversation(ctx):
    app, c = ctx
    b = booking()
    await publish(app, "booking.confirmed", b)
    guest = tok()
    host = tok(user=uuid.uuid4(), tenant=TENANT, role="owner")

    gn = (await c.get("/notifications", headers=guest)).json()
    assert gn[0]["kind"] == "booking_confirmed"
    hn = (await c.get("/notifications", headers=host)).json()
    assert hn[0]["kind"] == "new_booking"

    conv = (await c.get(f"/conversations/by-booking/{b['booking_id']}", headers=guest)).json()
    r = await c.post(f"/conversations/{conv['id']}/messages", json={"body": "What time is check-in?"}, headers=guest)
    assert r.status_code == 201 and r.json()["sender_role"] == "guest"
    r = await c.post(f"/conversations/{conv['id']}/messages", json={"body": "From 3pm, see you then!"}, headers=host)
    assert r.json()["sender_role"] == "host"
    msgs = (await c.get(f"/conversations/{conv['id']}/messages", headers=guest)).json()
    assert [m["sender_role"] for m in msgs] == ["system", "guest", "host"]
    # strangers and other tenants can't read it
    assert (await c.get(f"/conversations/{conv['id']}/messages", headers=tok(user=uuid.uuid4()))).status_code == 404
    other_host = tok(user=uuid.uuid4(), tenant=uuid.uuid4(), role="owner")
    assert (await c.get(f"/conversations/{conv['id']}/messages", headers=other_host)).status_code == 404

    # unread count + mark all read
    assert len((await c.get("/notifications?unread=true", headers=guest)).json()) == 2
    await c.post("/notifications/read-all", headers=guest)
    assert (await c.get("/notifications?unread=true", headers=guest)).json() == []

    assert await flush_emails(app) == 1
    emails = (await c.get("/admin/emails", headers=tok(admin=True))).json()
    assert emails[0]["status"] == "sent" and "Cliff cottage" in emails[0]["subject"]


async def test_cancellation_refund_and_welcome_emails(ctx):
    app, c = ctx
    await publish(app, "user.registered", {"user_id": str(GUEST), "email": "new@example.com", "full_name": "New Person"})
    b = booking(refund_amount=38800)
    await publish(app, "booking.confirmed", b)
    await publish(app, "booking.cancelled", b)
    await publish(app, "payment.refunded", {"booking_code": b["code"], "guest_email": b["guest_email"], "refund_amount": 38800,
                                            "currency": "USD"})
    emails = (await c.get("/admin/emails", headers=tok(admin=True))).json()
    assert sorted(e["template"] for e in emails) == ["booking_cancelled", "booking_confirmed", "payment_refunded", "welcome"]
    conv = (await c.get(f"/conversations/by-booking/{b['booking_id']}", headers=tok())).json()
    msgs = (await c.get(f"/conversations/{conv['id']}/messages", headers=tok())).json()
    assert msgs[-1]["body"].endswith("was cancelled.")
