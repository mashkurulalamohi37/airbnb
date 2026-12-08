"""End-to-end smoke test against a running stack (docker compose up), through the gateway.

Exercises: register -> workspace -> listing -> publish -> search -> quote -> hold -> pay ->
event-driven confirmation -> notifications -> host view -> cancel -> refund.
"""
import sys
import time
import uuid
from datetime import date, timedelta

import httpx

API = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080").rstrip("/") + "/api"


def wait_for(fn, what, timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        v = fn()
        if v:
            return v
        time.sleep(0.5)
    raise SystemExit(f"FAIL: timed out waiting for {what}")


def main():
    run = uuid.uuid4().hex[:6]
    c = httpx.Client(timeout=15)
    ok = lambda r: (r.raise_for_status(), r.json())[1]  # noqa: E731

    host = ok(c.post(f"{API}/identity/auth/register", json={"email": f"host-{run}@example.com", "password": "password1", "full_name": "Smoke Host"}))
    t = ok(c.post(f"{API}/identity/tenants", json={"name": f"Smoke {run}", "slug": f"smoke-{run}"},
                  headers={"Authorization": f"Bearer {host['access_token']}"}))
    H = {"Authorization": f"Bearer {t['access_token']}"}
    print("✓ host registered and workspace created")

    l = ok(c.post(f"{API}/catalog/host/listings", headers=H, json={
        "title": f"Smoke cottage {run}", "description": "A smoke-test cottage that is lovely and quiet.", "city": f"Smoketown{run}",
        "country": "Testland", "base_price": 10000, "cleaning_fee": 1000, "max_guests": 3, "cancellation_policy": "flexible"}))
    ok(c.post(f"{API}/catalog/host/listings/{l['id']}/publish", headers=H))
    print("✓ listing published")

    ci = date.today() + timedelta(days=30)
    co = ci + timedelta(days=2)
    stay = {"listing_id": l["id"], "check_in": ci.isoformat(), "check_out": co.isoformat(), "guests": 2}
    wait_for(lambda: c.post(f"{API}/booking/quotes", json=stay).status_code == 200, "booking to learn about the listing")
    found = ok(c.get(f"{API}/catalog/listings", params={"city": f"Smoketown{run}", "check_in": ci.isoformat(), "check_out": co.isoformat()}))
    assert found["total"] == 1, found
    print("✓ search with dates finds it")

    g = ok(c.post(f"{API}/identity/auth/register", json={"email": f"guest-{run}@example.com", "password": "password1", "full_name": "Smoke Guest"}))
    G = {"Authorization": f"Bearer {g['access_token']}"}
    quote = ok(c.post(f"{API}/booking/quotes", json=stay))
    b = ok(c.post(f"{API}/booking/bookings", json=stay, headers=G))
    assert b["status"] == "held" and b["total"] == quote["total"]
    print(f"✓ booking held: {b['code']} total {b['total']}")
    second = c.post(f"{API}/booking/bookings", json=stay, headers=G)
    assert second.status_code == 409, second.text
    print("✓ double booking refused (409)")

    pi = ok(c.post(f"{API}/payments/payment-intents", json={"booking_id": b["id"]}, headers=G))
    paid = ok(c.post(f"{API}/payments/payment-intents/{pi['id']}/confirm", headers=G,
                     json={"number": "4242 4242 4242 4242", "exp_month": 12, "exp_year": 2030, "cvc": "123"}))
    assert paid["status"] == "succeeded"
    wait_for(lambda: ok(c.get(f"{API}/booking/bookings/{b['id']}", headers=G))["status"] == "confirmed", "confirmation via RabbitMQ")
    print("✓ payment succeeded and booking confirmed via events")

    wait_for(lambda: any(n["kind"] == "booking_confirmed" for n in ok(c.get(f"{API}/comms/notifications", headers=G))), "guest notification")
    conv = wait_for(lambda: ok(c.get(f"{API}/comms/conversations", headers=H)), "conversation")
    ok(c.post(f"{API}/comms/conversations/{conv[0]['id']}/messages", json={"body": "Welcome!"}, headers=H))
    print("✓ notifications, email and guest-host conversation created")

    cancelled = ok(c.post(f"{API}/booking/bookings/{b['id']}/cancel", json={"reason": "smoke"}, headers=G))
    assert cancelled["refund_amount"] == b["total"]
    wait_for(lambda: ok(c.get(f"{API}/payments/payment-intents/{pi['id']}", headers=G))["status"] == "refunded", "refund")
    print("✓ cancellation refunded in full")

    assert c.post(f"{API}/booking/internal/availability", json={}).status_code == 404
    print("✓ internal routes are not exposed by the gateway")

    ok(c.post(f"{API}/catalog/host/listings/{l['id']}/archive", headers=H))
    print("✓ test stay archived so it never shows up in the marketplace")
    print("\nSMOKE TEST PASSED")


if __name__ == "__main__":
    main()
