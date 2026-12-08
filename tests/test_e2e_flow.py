"""The whole MVP journey across all five services in one process, wired through an in-memory bus.

host signs up -> creates workspace -> lists a place -> publishes -> guest searches -> quotes ->
holds -> pays (declined, then OK) -> booking confirmed -> emails/notifications/conversation ->
guest cancels -> refund lands in payments ledger.
"""
from datetime import timedelta

import pytest
from booking_service.main import create_app as booking_app
from booking_service.settings import Settings as BookingSettings
from catalog_service.main import create_app as catalog_app
from catalog_service.settings import Settings as CatalogSettings
from comms_service.main import create_app as comms_app
from comms_service.models import EmailMessage
from comms_service.settings import Settings as CommsSettings
from identity_service.main import create_app as identity_app
from identity_service.settings import Settings as IdentitySettings
from payments_service.main import create_app as payments_app
from payments_service.settings import Settings as PaymentsSettings
from platform_common.db import utcnow
from platform_common.events import InMemoryBus, relay_once
from platform_common.testing import asgi_client, bearer, running
from sqlalchemy import select

MEM = "sqlite+aiosqlite:///:memory:"


@pytest.fixture
async def platform():
    bus = InMemoryBus()
    apps = {
        "identity": identity_app(IdentitySettings(database_url=MEM), bus=bus, run_background=False),
        "catalog": catalog_app(CatalogSettings(database_url=MEM), bus=bus, run_background=False),
        "booking": booking_app(BookingSettings(database_url=MEM), bus=bus, run_background=False),
        "payments": payments_app(PaymentsSettings(database_url=MEM), bus=bus, run_background=False),
        "comms": comms_app(CommsSettings(database_url=MEM), bus=bus, run_background=False),
    }
    token = IdentitySettings().internal_token
    apps["catalog"].state.clients = {"booking": asgi_client(apps["booking"], token)}
    apps["payments"].state.clients = {"booking": asgi_client(apps["booking"], token)}

    async def drain():
        while True:
            n = 0
            for a in apps.values():
                n += await relay_once(a.state.db, a.state.bus)
            if n == 0:
                return

    async with running(apps["identity"]) as idc, running(apps["catalog"]) as cat, running(apps["booking"]) as bk, \
            running(apps["payments"]) as pay, running(apps["comms"]) as com:
        yield {"identity": idc, "catalog": cat, "booking": bk, "payments": pay, "comms": com}, drain, apps


async def test_full_guest_and_host_journey(platform):
    c, drain, apps = platform
    # host onboarding
    r = await c["identity"].post("/auth/register", json={"email": "hana@example.com", "password": "hostpass1", "full_name": "Hana Host"})
    r = await c["identity"].post("/tenants", json={"name": "Seaside Stays", "slug": "seaside"}, headers=bearer(r.json()["access_token"]))
    host = bearer(r.json()["access_token"])
    await drain()

    # listing
    r = await c["catalog"].post("/host/listings", headers=host, json={
        "title": "Cliff-top cottage", "description": "Quiet cottage above the bay with long sea views.", "city": "Lisbon",
        "country": "Portugal", "base_price": 10000, "cleaning_fee": 2000, "max_guests": 4, "cancellation_policy": "flexible"})
    lid = r.json()["id"]
    assert (await c["catalog"].post(f"/host/listings/{lid}/publish", headers=host)).status_code == 200
    await drain()
    await c["booking"].put(f"/host/listings/{lid}/pricing", headers=host, json={"min_nights": 2, "max_nights": 14,
                                                                              "weekly_discount_pct": 10, "monthly_discount_pct": 0})

    # guest search + quote + hold
    r = await c["identity"].post("/auth/register", json={"email": "gina@example.com", "password": "guestpass1", "full_name": "Gina Guest"})
    guest = bearer(r.json()["access_token"])
    ci = utcnow().date() + timedelta(days=21)
    co = ci + timedelta(days=3)
    found = (await c["catalog"].get("/listings", params={"q": "lisbon", "check_in": ci.isoformat(), "check_out": co.isoformat(), "guests": 2})).json()
    assert found["total"] == 1 and found["items"][0]["host_name"] == "Seaside Stays"
    stay = {"listing_id": lid, "check_in": ci.isoformat(), "check_out": co.isoformat(), "guests": 2}
    quote = (await c["booking"].post("/quotes", json=stay)).json()
    booking = (await c["booking"].post("/bookings", json=stay, headers=guest)).json()
    assert booking["status"] == "held" and booking["total"] == quote["total"]
    await drain()
    # search now hides it for those dates
    assert (await c["catalog"].get("/listings", params={"check_in": ci.isoformat(), "check_out": co.isoformat()})).json()["total"] == 0

    # pay: decline, then success
    intent = (await c["payments"].post("/payment-intents", json={"booking_id": booking["id"]}, headers=guest)).json()
    card = {"number": "4000 0000 0000 0002", "exp_month": 12, "exp_year": 2030, "cvc": "123"}
    assert (await c["payments"].post(f"/payment-intents/{intent['id']}/confirm", json=card, headers=guest)).json()["status"] == "failed"
    card["number"] = "4242 4242 4242 4242"
    assert (await c["payments"].post(f"/payment-intents/{intent['id']}/confirm", json=card, headers=guest)).json()["status"] == "succeeded"
    await drain()

    booking = (await c["booking"].get(f"/bookings/{booking['id']}", headers=guest)).json()
    assert booking["status"] == "confirmed"
    notes = (await c["comms"].get("/notifications", headers=guest)).json()
    assert {n["kind"] for n in notes} >= {"booking_confirmed", "payment_failed"}
    host_notes = (await c["comms"].get("/notifications", headers=host)).json()
    assert host_notes[0]["kind"] == "new_booking"
    conv = (await c["comms"].get("/conversations", headers=host)).json()[0]
    await c["comms"].post(f"/conversations/{conv['id']}/messages", json={"body": "Welcome! Keys are in the lockbox."}, headers=host)
    assert (await c["booking"].get("/host/bookings", headers=host)).json()[0]["code"] == booking["code"]

    # guest cancels 21 days out on a flexible policy: full refund flows to payments
    r = await c["booking"].post(f"/bookings/{booking['id']}/cancel", json={"reason": "Change of plans"}, headers=guest)
    assert r.json()["refund_amount"] == booking["total"]
    await drain()
    paid = (await c["payments"].get(f"/payment-intents/{intent['id']}", headers=guest)).json()
    assert paid["status"] == "refunded" and paid["amount_refunded"] == booking["total"]
    bal = (await c["payments"].get("/host/balance", headers=host)).json()["USD"]
    assert bal == {"available": 0, "pending": 0, "paid_out": 0}
    async with apps["comms"].state.db.sessionmaker() as s:
        templates = sorted(e.template for e in (await s.execute(select(EmailMessage))).scalars())
    assert templates == ["booking_cancelled", "booking_confirmed", "payment_refunded", "tenant_welcome", "welcome", "welcome"]
