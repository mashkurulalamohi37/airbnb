"""Load demo data through the public API gateway, ready for a client walkthrough. Safe to run more than once.

    python scripts/seed.py                 # gateway on http://localhost:8080
    python scripts/seed.py http://host:8080

Creates 5 host companies with 18 stays, 8 guests, review history, and live activity relative to today:
guests checked in now, arrivals this week, upcoming stays, completed stays with reviews, a cancellation
with refund, guest-host messages, seasonal prices, team members and payouts (one paid, some pending).
The activity is only created on the first run (when the demo guest has no trips yet).
"""
import os
import sys
import time
from datetime import date, timedelta

import httpx

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from demo_data import (  # noqa: E402
    ADMIN,
    CHATS,
    CHECK_IN,
    GUESTS,
    HOSTS,
    PASSWORD,
    REVIEW_COUNTS,
    REVIEW_TEXTS,
    REVIEWERS,
    RULES,
)

API = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080").rstrip("/") + "/api"
CARD = {"number": "4242 4242 4242 4242", "exp_month": 12, "exp_year": 2030, "cvc": "123"}


class PoliteClient(httpx.Client):
    """The gateway rate-limits each client (HTTP 503/429). Back off and retry instead of failing the seed."""

    def request(self, *args, **kwargs):
        for attempt in range(8):
            r = super().request(*args, **kwargs)
            if r.status_code not in (429, 503):
                return r
            time.sleep(0.3 * (attempt + 1))
        return r


def photos_for(key: str, room: int) -> list[dict]:
    shots = [{"url": f"/photos/{key}-{i}.jpg", "caption": c} for i, c in ((1, ""), (2, ""), (3, ""))]
    second = room % 6 + 1
    return shots + [{"url": f"/photos/room-{room}.jpg", "caption": "Bedroom"},
                    {"url": f"/photos/room-{second}.jpg", "caption": "Second bedroom"}]


def ok(r: httpx.Response) -> dict | list:
    if r.status_code >= 400:
        raise SystemExit(f"{r.request.method} {r.request.url} -> {r.status_code}: {r.text}")
    return r.json() if r.content else {}


def wait_for(fn, what: str, timeout: float = 30):
    end = time.time() + timeout
    while time.time() < end:
        try:
            v = fn()
            if v:
                return v
        except httpx.HTTPError:
            pass
        time.sleep(0.4)
    raise SystemExit(f"Timed out waiting for {what}")


def H(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def account(c: httpx.Client, email: str, name: str, password: str = PASSWORD) -> str:
    r = c.post(f"{API}/identity/auth/register", json={"email": email, "password": password, "full_name": name})
    if r.status_code == 409:
        r = c.post(f"{API}/identity/auth/login", json={"email": email, "password": password})
    return ok(r)["access_token"]


def host_workspace(c: httpx.Client, h: dict) -> str:
    """Log the host in, create their company workspace if needed, and return a token scoped to it."""
    token = account(c, *h["user"])
    me = ok(c.get(f"{API}/identity/me", headers=H(token)))
    mine = [m for m in me["memberships"] if m["tenant_slug"] == h["tenant"]["slug"]]
    if mine:
        return ok(c.post(f"{API}/identity/auth/switch-tenant", json={"tenant_id": mine[0]["tenant_id"]}, headers=H(token)))["access_token"]
    return ok(c.post(f"{API}/identity/tenants", json=h["tenant"], headers=H(token)))["access_token"]


BASE_AMENITIES = ["essentials", "hot_water", "hair_dryer", "smoke_alarm", "carbon_monoxide_alarm", "fire_extinguisher", "first_aid_kit"]
TYPE_AMENITIES = {
    "house": ["iron", "coffee_maker", "fridge", "microwave", "dishwasher", "outdoor_dining", "long_stays", "crib"],
    "apartment": ["iron", "coffee_maker", "fridge", "microwave", "long_stays", "luggage_dropoff", "city_view"],
    "villa": ["coffee_maker", "fridge", "bathtub", "safe", "outdoor_dining", "room_service", "airport_shuttle"],
    "cabin": ["coffee_maker", "fridge", "bathtub", "outdoor_dining", "mountain_view", "long_stays"],
    "cottage": ["coffee_maker", "fridge", "outdoor_dining", "luggage_dropoff"],
    "resort_room": ["coffee_maker", "fridge", "bathtub", "safe", "room_service", "airport_shuttle", "luggage_dropoff"],
    "hotel_room": ["coffee_maker", "safe", "room_service", "luggage_dropoff", "bathtub"],
    "guesthouse": ["coffee_maker", "safe", "luggage_dropoff", "outdoor_dining", "city_view"],
    "unique_stay": ["coffee_maker", "outdoor_dining", "luggage_dropoff"],
}


def full_amenities(spec: dict) -> list[str]:
    """The host's headline amenities plus the everyday ones every listing of that kind has."""
    extra = BASE_AMENITIES + TYPE_AMENITIES.get(spec["property_type"], [])
    return list(dict.fromkeys(spec["amenities"] + extra))


def upsert_listings(c: httpx.Client, h: dict, token: str) -> list[dict]:
    existing = {l["title"]: l for l in ok(c.get(f"{API}/catalog/host/listings", headers=H(token)))}
    out = []
    for spec in h["listings"]:
        spec = dict(spec)
        photos = photos_for(spec.pop("photos"), spec.pop("room"))
        body = spec | {"amenities": full_amenities(spec), "photos": photos, "house_rules": RULES, "check_in_instructions": CHECK_IN}
        if spec["title"] in existing:
            l = ok(c.patch(f"{API}/catalog/host/listings/{existing[spec['title']]['id']}", json=body, headers=H(token)))
        else:
            l = ok(c.post(f"{API}/catalog/host/listings", json=body, headers=H(token)))
            print("  + listed", spec["title"])
        if l["status"] != "published":
            ok(c.post(f"{API}/catalog/host/listings/{l['id']}/publish", headers=H(token)))
        out.append(l | {"_host_token": token})
    return out


def price_setup(c: httpx.Client, l: dict, today: date):
    token = l["_host_token"]
    ok(c.put(f"{API}/booking/host/listings/{l['id']}/pricing", headers=H(token), json={
        "weekend_price": round(l["base_price"] * 1.15 / 100) * 100, "min_nights": 1, "max_nights": 30,
        "weekly_discount_pct": 10, "monthly_discount_pct": 20}))
    if not ok(c.get(f"{API}/booking/host/listings/{l['id']}/seasonal-rates", headers=H(token))):
        start = date(today.year, 12, 20) if today < date(today.year, 12, 20) else date(today.year + 1, 12, 20)
        ok(c.post(f"{API}/booking/host/listings/{l['id']}/seasonal-rates", headers=H(token), json={
            "label": "Festive season", "start_date": start.isoformat(), "end_date": (start + timedelta(days=14)).isoformat(),
            "nightly_price": round(l["base_price"] * 1.25 / 100) * 100}))


def book(c: httpx.Client, guest_token: str, l: dict, start: date, nights: int, guests: int, note: str = "") -> dict:
    stay = {"listing_id": l["id"], "check_in": start.isoformat(), "check_out": (start + timedelta(days=nights)).isoformat(),
            "guests": guests, "special_requests": note}
    b = ok(c.post(f"{API}/booking/bookings", json=stay, headers=H(guest_token)))
    pi = ok(c.post(f"{API}/payments/payment-intents", json={"booking_id": b["id"]}, headers=H(guest_token)))
    ok(c.post(f"{API}/payments/payment-intents/{pi['id']}/confirm", json=CARD, headers=H(guest_token)))
    wait_for(lambda: ok(c.get(f"{API}/booking/bookings/{b['id']}", headers=H(guest_token)))["status"] == "confirmed",
             f"booking {b['code']} to confirm")
    return b


def host_action(c: httpx.Client, l: dict, booking: dict, action: str):
    ok(c.post(f"{API}/booking/host/bookings/{booking['id']}/{action}", headers=H(l["_host_token"])))


def chat(c: httpx.Client, guest_token: str, l: dict, booking: dict, lines: tuple[str, str]):
    conv = wait_for(lambda: (lambda r: r.json() if r.status_code == 200 else None)(
        c.get(f"{API}/comms/conversations/by-booking/{booking['id']}", headers=H(guest_token))), "conversation")
    ok(c.post(f"{API}/comms/conversations/{conv['id']}/messages", json={"body": lines[0]}, headers=H(guest_token)))
    ok(c.post(f"{API}/comms/conversations/{conv['id']}/messages", json={"body": lines[1]}, headers=H(l["_host_token"])))


CATEGORIES = ["cleanliness", "accuracy", "checkin", "communication", "location", "value"]


def scores(rating: int, seed: int) -> dict:
    """Category scores near the overall rating, with each category leaning its own way so the breakdown looks real."""
    drop = {"cleanliness": 8, "accuracy": 5, "checkin": 2, "communication": 1, "location": 4, "value": 14}  # % of 5s scored 4
    lift = {"cleanliness": 50, "accuracy": 40, "checkin": 75, "communication": 80, "location": 65, "value": 30}  # % of lower ones +1
    out = {}
    for j, cat in enumerate(CATEGORIES):
        roll = (seed * 37 + j * 53 + seed * j * 11) % 100
        out[cat] = rating - 1 if rating == 5 and roll < drop[cat] else min(5, rating + 1) if rating < 5 and roll < lift[cat] else rating
    return out


def import_reviews(c: httpx.Client, admin: str, listings: list[dict], today: date):
    for i, l in enumerate(listings):
        page = ok(c.get(f"{API}/catalog/listings/{l['id']}/reviews?limit=100"))
        imported = [r for r in page["items"] if r["source"] == "imported"]
        if imported and all(r.get("cleanliness") for r in imported):
            continue
        if imported:  # older demo data without category scores: replace it
            ok(c.delete(f"{API}/catalog/admin/listings/{l['id']}/reviews/imported", headers=H(admin)))
        n = REVIEW_COUNTS[i % len(REVIEW_COUNTS)]
        items = []
        for k in range(n):
            rating, text = REVIEW_TEXTS[(i * 5 + k) % len(REVIEW_TEXTS)]
            who, where = REVIEWERS[(i * 3 + k) % len(REVIEWERS)]
            month = today.replace(day=1) - timedelta(days=30 * (k + 1))
            items.append({"author_name": who, "author_location": where, "rating": rating, "body": text,
                          "stayed_on": month.strftime("%Y-%m"), **scores(rating, i * 31 + k)})
        ok(c.post(f"{API}/catalog/admin/listings/{l['id']}/reviews/import", json=items, headers=H(admin)))
    print(f"  reviews imported for {len(listings)} stays")


def activity(c: httpx.Client, listings: list[dict], guests: list[str], today: date):
    """Bookings in every state, relative to today, so dashboards, calendars and trips all have something to show."""
    completed_today, in_house = {0, 5, 9, 13}, {1, 6, 10, 14, 16}
    reviews = ["Wonderful from start to finish. Spotless, calm and the host was lovely. We'll be back.",
               "Even better in person. Comfortable beds, great light and a really easy check-in.",
               "Perfect little escape. Everything we needed and a few things we didn't know we needed.",
               "Five stars. The location is unbeatable and the host's recommendations made our trip."]
    count = 0
    chats = iter(CHATS)
    for i, l in enumerate(listings):
        g = lambda k: guests[(i + k) % len(guests)]  # noqa: E731
        party = min(2, l["max_guests"])
        wait_for(lambda: c.post(f"{API}/booking/quotes", json={"listing_id": l["id"], "check_in": (today + timedelta(days=60)).isoformat(),
                                                                "check_out": (today + timedelta(days=61)).isoformat(), "guests": 1}).status_code == 200,
                 "booking service to learn about the listing")
        first_free = 0
        if i in completed_today:
            b = book(c, g(0), l, today, 1, party)
            host_action(c, l, b, "check-in")
            host_action(c, l, b, "check-out")
            ok(c.post(f"{API}/catalog/listings/{l['id']}/reviews", headers=H(g(0)),
                      json={"booking_id": b["id"], "rating": 5, **scores(5, i), "body": reviews[len(reviews) - 1 - (i % len(reviews))]}))
            first_free, count = 1, count + 1
        if i in in_house:
            b = book(c, g(1), l, today, 3, party, "Arriving in the afternoon.")
            host_action(c, l, b, "check-in")
            first_free, count = 3, count + 1
        start = today + timedelta(days=max(first_free + 1, 2 + i % 4))
        for k in range(2 + i % 3):
            nights = (3, 4, 2, 5)[k % 4]
            b = book(c, g(k + 2), l, start, nights, party)
            count += 1
            if k == 0 and i < 10:
                lines = next(chats, None)
                if lines:
                    chat(c, g(k + 2), l, b, lines)
            start += timedelta(days=nights + 3 + (i + k) % 5)
        if i in {3, 11}:
            b = book(c, g(5), l, today + timedelta(days=40), 3, party)
            ok(c.post(f"{API}/booking/bookings/{b['id']}/cancel", json={"reason": "Change of travel plans"}, headers=H(g(5))))
            count += 1
        if i == 2:
            ok(c.post(f"{API}/booking/host/listings/{l['id']}/blocks", headers=H(l["_host_token"]), json={
                "start_date": (today + timedelta(days=45)).isoformat(), "end_date": (today + timedelta(days=48)).isoformat(),
                "reason": "maintenance", "note": "Repainting the veranda"}))
    print(f"  {count} bookings created (in-house, completed with reviews, upcoming and cancelled)")


def payouts(c: httpx.Client, admin: str, host_tokens: list[str]):
    for k, token in enumerate(host_tokens[:3]):
        r = c.post(f"{API}/payments/host/payouts", headers=H(token))
        if r.status_code == 201 and k == 0:
            for po in r.json():
                ok(c.post(f"{API}/payments/admin/payouts/{po['id']}/mark-paid", headers=H(admin)))
    print("  payouts requested (Harbor & Pine paid, others pending review)")


def main():
    today = date.today()
    with PoliteClient(timeout=30) as c:
        wait_for(lambda: c.get(f"{API}/identity/healthz").status_code == 200, "the API gateway", timeout=120)
        admin = ok(c.post(f"{API}/identity/auth/login", json={"email": ADMIN[0], "password": ADMIN[1]}))["access_token"]
        guests = [account(c, email, name) if email != GUESTS[0][0] else account(c, email, name, "guest12345") for email, name in GUESTS]

        listings, host_tokens = [], []
        for h in HOSTS:
            token = host_workspace(c, h)
            host_tokens.append(token)
            ok(c.patch(f"{API}/identity/tenants/current", json={"branding": h["branding"]}, headers=H(token)))
            for email, name, role in h["team"]:
                account(c, email, name)
                r = c.post(f"{API}/identity/tenants/current/members", json={"email": email, "role": role}, headers=H(token))
                if r.status_code not in (201, 409):
                    ok(r)
            time.sleep(1.5)  # let catalog receive the company's plan limits
            listings += upsert_listings(c, h, token)
        print(f"  {len(HOSTS)} host companies, {len(listings)} stays")

        for l in listings:
            wait_for(lambda: c.get(f"{API}/booking/host/listings/{l['id']}/pricing", headers=H(l["_host_token"])).status_code == 200,
                     "booking service to learn about the listing")
            price_setup(c, l, today)
        import_reviews(c, admin, listings, today)

        if ok(c.get(f"{API}/booking/me/bookings", headers=H(guests[0]))):
            print("  activity already present, skipping bookings")
        else:
            activity(c, listings, guests, today)
            payouts(c, admin, host_tokens)
            for idx in (2, 6, 8, 15):
                c.put(f"{API}/catalog/me/wishlist/{listings[idx]['id']}", headers=H(guests[0]))

    print("\nDemo accounts (password in brackets):")
    print(f"  platform admin : {ADMIN[0]} ({ADMIN[1]})")
    for h in HOSTS:
        print(f"  host           : {h['user'][0]} ({PASSWORD})  -> {h['tenant']['name']}")
    print(f"  guest          : {GUESTS[0][0]} (guest12345)  [{GUESTS[0][1]}]")


if __name__ == "__main__":
    main()
