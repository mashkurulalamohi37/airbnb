import asyncio
import uuid
from datetime import date, timedelta

import pytest
from booking_service import service as svc
from booking_service.main import create_app
from booking_service.pricing import build_quote, refund_for_cancellation
from booking_service.settings import Settings
from platform_common.db import utcnow
from platform_common.events import InMemoryBus, relay_once
from platform_common.security import Principal, create_access_token
from platform_common.testing import bearer, database_url_for_tests, reset_database, running

S = Settings(database_url=database_url_for_tests("booking"))
TENANT = uuid.uuid4()
LISTING = uuid.uuid4()
TODAY = utcnow().date()


def tok(user=None, tenant=None, role=None, email="guest@example.com", admin=False):
    p = Principal(user_id=user or uuid.uuid4(), email=email, name="Gina Guest", tenant_id=tenant, tenant_role=role,
                  platform_role="platform_admin" if admin else "user")
    return bearer(create_access_token(p, S.jwt_secret, S.jwt_issuer, 60))


HOST = tok(tenant=TENANT, role="owner", email="host@example.com")


@pytest.fixture
async def ctx():
    await reset_database(S.database_url)
    app = create_app(S, run_background=False, bus=InMemoryBus())
    async with running(app) as client:
        await app.state.bus.publish({"id": str(uuid.uuid4()), "type": "listing.published", "data": {
            "listing_id": str(LISTING), "tenant_id": str(TENANT), "title": "Cliff cottage", "status": "published",
            "max_guests": 4, "base_price": 10000, "cleaning_fee": 2000, "currency": "USD",
            "cancellation_policy": "moderate", "city": "Lisbon", "country": "Portugal"}})
        yield app, client


def stay(days_ahead=30, nights=3, guests=2):
    ci = TODAY + timedelta(days=days_ahead)
    return {"listing_id": str(LISTING), "check_in": ci.isoformat(), "check_out": (ci + timedelta(days=nights)).isoformat(), "guests": guests}


async def pay(app, booking_id):
    await app.state.bus.publish({"id": str(uuid.uuid4()), "type": "payment.succeeded", "data": {
        "booking_id": booking_id, "payment_intent_id": str(uuid.uuid4()), "amount": 1}})


def test_quote_math():
    class L:  # minimal listing
        base_price, weekend_price, cleaning_fee, currency = 10000, 15000, 2000, "USD"
        weekly_discount_pct, monthly_discount_pct = 10, 0

    friday = date(2027, 1, 1)  # a Friday
    q = build_quote(L, friday, friday + timedelta(days=7), [], 10, 5)
    assert q.nights == 7 and q.subtotal == 2 * 15000 + 5 * 10000
    assert q.discount == 8000
    base = 80000 - 8000 + 2000
    assert q.service_fee == round(base * 0.10) and q.taxes == round(base * 0.05)
    assert q.total == base + q.service_fee + q.taxes


def test_refund_policies():
    class B:
        status, total, service_fee = "confirmed", 11000, 1000
        check_in = date(2027, 6, 20)

    B.cancellation_policy = "strict"
    assert refund_for_cancellation(B, date(2027, 6, 1), "guest")[0] == 11000
    assert refund_for_cancellation(B, date(2027, 6, 10), "guest")[0] == 5000
    assert refund_for_cancellation(B, date(2027, 6, 18), "guest")[0] == 0
    assert refund_for_cancellation(B, date(2027, 6, 18), "host")[0] == 11000
    B.cancellation_policy = "moderate"
    assert refund_for_cancellation(B, date(2027, 6, 17), "guest")[0] == 5000


async def test_quote_hold_pay_confirm_flow(ctx):
    app, c = ctx
    q = (await c.post("/quotes", json=stay())).json()
    assert q["available"] and q["subtotal"] == 30000 and q["total"] == 30000 + 2000 + 3200 + 1600
    guest_id = uuid.uuid4()
    g = tok(user=guest_id)
    r = await c.post("/bookings", json=stay(), headers=g)
    assert r.status_code == 201, r.text
    b = r.json()
    assert b["status"] == "held" and b["total"] == q["total"] and b["hold_expires_at"]

    # dates are now taken
    assert (await c.post("/quotes", json=stay())).json()["available"] is False
    r = await c.post("/bookings", json=stay(days_ahead=31, nights=1), headers=tok())
    assert r.status_code == 409 and r.json()["error"]["code"] == "dates_unavailable"

    await pay(app, b["id"])
    b = (await c.get(f"/bookings/{b['id']}", headers=g)).json()
    assert b["status"] == "confirmed" and b["payment_intent_id"]
    assert [x["code"] for x in (await c.get("/me/bookings?scope=upcoming", headers=g)).json()] == [b["code"]]
    assert len((await c.get("/host/bookings", headers=HOST)).json()) == 1
    cal = (await c.get(f"/host/listings/{LISTING}/calendar", params={"start": stay()["check_in"], "days": 4}, headers=HOST)).json()
    assert [d["status"] for d in cal] == ["booked", "booked", "booked", "available"]

    await relay_once(app.state.db, app.state.bus)
    types = [e["type"] for e in app.state.bus.published]
    assert "booking.held" in types and "booking.confirmed" in types


@pytest.mark.skipif(S.database_url.startswith("sqlite"), reason="needs PostgreSQL transaction isolation")
async def test_concurrent_holds_only_one_wins(ctx):
    app, c = ctx
    results = await asyncio.gather(*[c.post("/bookings", json=stay(days_ahead=60), headers=tok()) for _ in range(5)])
    codes = sorted(r.status_code for r in results)
    assert codes == [201, 409, 409, 409, 409]


async def test_rules_blocks_and_seasonal_pricing(ctx):
    app, c = ctx
    r = await c.put(f"/host/listings/{LISTING}/pricing", json={"min_nights": 2, "max_nights": 10, "weekly_discount_pct": 0,
                                                              "monthly_discount_pct": 0, "weekend_price": None}, headers=HOST)
    assert r.status_code == 200
    assert (await c.post("/quotes", json=stay(nights=1))).json()["error"]["code"] == "min_nights"
    assert (await c.post("/quotes", json=stay(guests=9))).json()["error"]["code"] == "too_many_guests"

    s = stay(days_ahead=90, nights=3)
    r = await c.post(f"/host/listings/{LISTING}/seasonal-rates", json={"start_date": s["check_in"], "end_date": s["check_out"],
                                                                      "nightly_price": 20000, "label": "Festival"}, headers=HOST)
    assert r.status_code == 201
    assert (await c.post("/quotes", json=s)).json()["subtotal"] == 60000

    blk = await c.post(f"/host/listings/{LISTING}/blocks", json={"start_date": s["check_in"], "end_date": s["check_out"],
                                                                "reason": "maintenance"}, headers=HOST)
    assert blk.status_code == 201
    assert (await c.post("/bookings", json=s, headers=tok())).status_code == 409
    # overlapping block is refused, deleting frees the dates
    assert (await c.post(f"/host/listings/{LISTING}/blocks", json={"start_date": s["check_in"], "end_date": s["check_out"]},
                         headers=HOST)).status_code == 409
    await c.delete(f"/host/blocks/{blk.json()['id']}", headers=HOST)
    assert (await c.post("/bookings", json=s, headers=tok())).status_code == 201

    # another tenant cannot touch this listing
    other = tok(tenant=uuid.uuid4(), role="owner")
    assert (await c.get(f"/host/listings/{LISTING}/calendar", headers=other)).status_code == 404


async def test_expiry_cancellation_and_late_payment(ctx):
    app, c = ctx
    guest = uuid.uuid4()
    g = tok(user=guest)
    b = (await c.post("/bookings", json=stay(days_ahead=20), headers=g)).json()
    # force the hold to expire
    async with app.state.db.sessionmaker() as s:
        row = await s.get(svc.Booking, uuid.UUID(b["id"]))
        row.hold_expires_at = utcnow() - timedelta(minutes=1)
        await s.commit()
        assert await svc.expire_holds(s) == 1
    assert (await c.get(f"/bookings/{b['id']}", headers=g)).json()["status"] == "expired"
    await pay(app, b["id"])  # late payment must be refunded, not confirmed
    await relay_once(app.state.db, app.state.bus)
    assert any(e["type"] == "booking.confirmation_failed" for e in app.state.bus.published)

    # confirmed booking cancelled by guest 20 days out on moderate policy: full refund
    b2 = (await c.post("/bookings", json=stay(days_ahead=20), headers=g)).json()
    await pay(app, b2["id"])
    preview = (await c.get(f"/bookings/{b2['id']}/cancellation", headers=g)).json()
    assert preview["refund_amount"] == b2["total"]
    r = await c.post(f"/bookings/{b2['id']}/cancel", json={"reason": "plans changed"}, headers=g)
    assert r.json()["status"] == "cancelled" and r.json()["refund_amount"] == b2["total"]
    assert (await c.post("/quotes", json=stay(days_ahead=20))).json()["available"] is True

    # a stranger cannot see or cancel it
    assert (await c.get(f"/bookings/{b2['id']}", headers=tok())).status_code == 404


async def test_host_operations_and_internal_api(ctx):
    app, c = ctx
    g = tok()
    s = stay(days_ahead=0, nights=2)
    b = (await c.post("/bookings", json=s, headers=g)).json()
    await pay(app, b["id"])
    fd = tok(tenant=TENANT, role="front_desk")
    assert (await c.post(f"/host/bookings/{b['id']}/cancel", headers=fd)).status_code == 403
    assert (await c.post(f"/host/bookings/{b['id']}/check-in", headers=fd)).json()["status"] == "checked_in"
    assert (await c.post(f"/host/bookings/{b['id']}/check-out", headers=fd)).json()["status"] == "completed"
    dash = (await c.get("/host/dashboard", headers=HOST)).json()
    assert dash["published_listings"] == 1 and dash["revenue_this_month"] >= 0

    assert (await c.post("/internal/availability", json={"listing_ids": [str(LISTING)], "check_in": s["check_in"],
                                                          "check_out": s["check_out"]})).status_code == 403
    hdr = {"x-internal-token": S.internal_token}
    r = await c.post("/internal/availability", headers=hdr, json={"listing_ids": [str(LISTING)],
                                                                  "check_in": stay(days_ahead=5)["check_in"], "check_out": stay(days_ahead=5)["check_out"]})
    assert r.json()["available"] == [str(LISTING)]
    assert (await c.get(f"/internal/bookings/{b['id']}", headers=hdr)).json()["code"] == b["code"]
    summary = (await c.get("/admin/bookings/summary", headers=tok(admin=True))).json()
    assert summary["gmv"]["USD"] == b["total"]
