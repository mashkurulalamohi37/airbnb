import uuid
from datetime import timedelta

import httpx
import pytest
from payments_service.ledger import refund_split, split_charge
from payments_service.main import create_app
from payments_service.models import PaymentIntent
from payments_service.settings import Settings
from platform_common.db import utcnow
from platform_common.events import InMemoryBus, relay_once
from platform_common.security import Principal, create_access_token
from platform_common.testing import bearer, database_url_for_tests, reset_database, running

S = Settings(database_url=database_url_for_tests("payments"))
TENANT = uuid.uuid4()
GUEST = uuid.uuid4()
BOOKINGS: dict[str, dict] = {}
OK_CARD = {"number": "4242 4242 4242 4242", "exp_month": 12, "exp_year": 2030, "cvc": "123"}
BAD_CARD = OK_CARD | {"number": "4000 0000 0000 0002"}


def tok(user=GUEST, tenant=None, role=None, admin=False):
    p = Principal(user_id=user, email="g@example.com", tenant_id=tenant, tenant_role=role,
                  platform_role="platform_admin" if admin else "user")
    return bearer(create_access_token(p, S.jwt_secret, S.jwt_issuer, 60))


def fake_booking(request: httpx.Request):
    bid = request.url.path.rsplit("/", 1)[-1]
    b = BOOKINGS.get(bid)
    return httpx.Response(200, json=b) if b else httpx.Response(404, json={})


def add_booking(total=11000, service_fee=1000, taxes=500, check_in_offset=10, status="held"):
    bid = str(uuid.uuid4())
    BOOKINGS[bid] = {"id": bid, "code": "NABC1234", "tenant_id": str(TENANT), "guest_id": str(GUEST), "guest_email": "g@example.com",
                     "status": status, "total": total, "service_fee": service_fee, "taxes": taxes, "currency": "USD",
                     "check_in": (utcnow().date() + timedelta(days=check_in_offset)).isoformat()}
    return bid


@pytest.fixture
async def ctx():
    await reset_database(S.database_url)
    app = create_app(S, run_background=False, bus=InMemoryBus())
    app.state.clients = {"booking": httpx.AsyncClient(transport=httpx.MockTransport(fake_booking), base_url="http://b")}
    async with running(app) as c:
        yield app, c


def test_split_and_partial_refund_math():
    commission, host = split_charge(11500, 1000, 500, 12)
    assert commission == 1200 and host == 8800
    i = PaymentIntent(amount=11500, service_fee=1000, taxes=500, commission_amount=1200, host_amount=8800, amount_refunded=0)
    full = refund_split(i, 11500)
    assert sum(full.values()) == 11500
    half = refund_split(i, 5250)  # 50% of everything except the service fee
    assert half["service_fee"] == 0 and sum(half.values()) == 5250 and half["tax"] == 250


async def test_pay_decline_retry_and_ledger(ctx):
    app, c = ctx
    bid = add_booking()
    r = await c.post("/payment-intents", json={"booking_id": bid}, headers=tok())
    assert r.status_code == 201
    intent = r.json()
    assert intent["amount"] == 11000
    # same booking -> same intent
    assert (await c.post("/payment-intents", json={"booking_id": bid}, headers=tok())).json()["id"] == intent["id"]
    # someone else's booking
    assert (await c.post("/payment-intents", json={"booking_id": bid}, headers=tok(user=uuid.uuid4()))).status_code == 404

    r = await c.post(f"/payment-intents/{intent['id']}/confirm", json=BAD_CARD, headers=tok())
    assert r.json()["status"] == "failed" and r.json()["failure_reason"] == "Card declined"
    r = await c.post(f"/payment-intents/{intent['id']}/confirm", json=OK_CARD, headers=tok())
    assert r.json()["status"] == "succeeded" and r.json()["card_last4"] == "4242"
    # retrying a succeeded payment is a no-op
    assert (await c.post(f"/payment-intents/{intent['id']}/confirm", json=OK_CARD, headers=tok())).json()["status"] == "succeeded"

    await relay_once(app.state.db, app.state.bus)
    assert [e["type"] for e in app.state.bus.published] == ["payment.failed", "payment.succeeded"]

    host = tok(user=uuid.uuid4(), tenant=TENANT, role="owner")
    bal = (await c.get("/host/balance", headers=host)).json()
    # 11000 - 1000 fee - 500 tax = 9500, 12% commission = 1140, host 8360 pending until check-in
    assert bal["USD"] == {"available": 0, "pending": 8360, "paid_out": 0}
    assert (await c.post("/host/payouts", headers=host)).status_code == 400
    summary = (await c.get("/admin/finance/summary", headers=tok(admin=True))).json()["USD"]
    assert summary["guest_charge"] == 11000 and summary["commission"] == 1140 and summary["service_fee"] == 1000


async def test_refund_on_cancellation_and_payout(ctx):
    app, c = ctx
    bid = add_booking(check_in_offset=0)
    intent = (await c.post("/payment-intents", json={"booking_id": bid}, headers=tok())).json()
    await c.post(f"/payment-intents/{intent['id']}/confirm", json=OK_CARD, headers=tok())
    host = tok(user=uuid.uuid4(), tenant=TENANT, role="owner")
    assert (await c.get("/host/balance", headers=host)).json()["USD"]["available"] == 8360

    ev = {"id": str(uuid.uuid4()), "type": "booking.cancelled", "data": {"booking_id": bid, "refund_amount": 5000}}
    await app.state.bus.publish(ev)
    await app.state.bus.publish(ev)  # redelivery must not refund twice
    r = (await c.get(f"/payment-intents/{intent['id']}", headers=tok())).json()
    assert r["status"] == "partially_refunded" and r["amount_refunded"] == 5000
    avail = (await c.get("/host/balance", headers=host)).json()["USD"]["available"]
    assert avail < 8360

    payouts = (await c.post("/host/payouts", headers=host)).json()
    assert payouts[0]["amount"] == avail
    assert (await c.get("/host/balance", headers=host)).json()["USD"]["available"] == 0
    assert (await c.post("/host/payouts", headers=tok(user=uuid.uuid4(), tenant=TENANT, role="front_desk"))).status_code == 403
    admin = tok(admin=True)
    pid = (await c.get("/admin/payouts", headers=admin)).json()[0]["id"]
    assert (await c.post(f"/admin/payouts/{pid}/mark-paid", headers=admin)).json()["status"] == "paid"


async def test_cannot_pay_non_held_booking_and_tenant_commission(ctx):
    app, c = ctx
    bid = add_booking(status="expired")
    assert (await c.post("/payment-intents", json={"booking_id": bid}, headers=tok())).status_code == 409
    await c.put(f"/admin/tenants/{TENANT}/commission", json={"commission_pct": 5}, headers=tok(admin=True))
    bid = add_booking()
    intent = (await c.post("/payment-intents", json={"booking_id": bid}, headers=tok())).json()
    await c.post(f"/payment-intents/{intent['id']}/confirm", json=OK_CARD, headers=tok())
    summary = (await c.get("/admin/finance/summary", headers=tok(admin=True))).json()["USD"]
    assert summary["commission"] == 475

    # late-payment refund flow
    await app.state.bus.publish({"id": str(uuid.uuid4()), "type": "booking.confirmation_failed", "data": {"booking_id": bid}})
    assert (await c.get(f"/payment-intents/{intent['id']}", headers=tok())).json()["status"] == "refunded"
