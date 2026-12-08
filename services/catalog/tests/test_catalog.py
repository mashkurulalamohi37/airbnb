import json
import uuid

import httpx
import pytest
from catalog_service.main import create_app
from catalog_service.settings import Settings
from platform_common.events import InMemoryBus, relay_once
from platform_common.security import Principal, create_access_token
from platform_common.testing import bearer, database_url_for_tests, reset_database, running

S = Settings(database_url=database_url_for_tests("catalog"))
TENANT = uuid.uuid4()
UNAVAILABLE: set[str] = set()


def token(tenant=TENANT, role="owner", user=None):
    p = Principal(user_id=user or uuid.uuid4(), email="h@example.com", tenant_id=tenant, tenant_role=role)
    return create_access_token(p, S.jwt_secret, S.jwt_issuer, 60)


BOOKINGS: dict[str, dict] = {}


def fake_booking(request: httpx.Request):
    if request.url.path.startswith("/internal/bookings/"):
        b = BOOKINGS.get(request.url.path.rsplit("/", 1)[1])
        return httpx.Response(200, json=b) if b else httpx.Response(404, json={})
    body = json.loads(request.content)
    return httpx.Response(200, json={"available": [i for i in body["listing_ids"] if i not in UNAVAILABLE]})


@pytest.fixture
async def ctx():
    await reset_database(S.database_url)
    bus = InMemoryBus()
    app = create_app(S, run_background=False, bus=bus)
    app.state.clients = {"booking": httpx.AsyncClient(transport=httpx.MockTransport(fake_booking), base_url="http://booking")}
    async with running(app) as client:
        yield app, client


async def tenant_event(app, status="active", max_listings=3):
    await app.state.bus.publish({"id": str(uuid.uuid4()), "type": "tenant.updated", "data": {
        "tenant_id": str(TENANT), "slug": "seaside", "name": "Seaside Stays", "status": status,
        "branding": {}, "max_listings": max_listings}})


GOOD = dict(title="Cliff-top cottage", description="A quiet cottage above the bay with sea views.", city="Lisbon",
            country="Portugal", base_price=12000, cleaning_fee=3000, max_guests=4, amenities=["wifi", "kitchen", "sea_view"],
            lat=38.7, lng=-9.1)


async def test_listing_lifecycle_and_search(ctx):
    app, c = ctx
    await tenant_event(app)
    h = bearer(token())
    r = await c.post("/host/listings", json={"title": "Draft only"}, headers=h)
    assert r.status_code == 201
    draft_id = r.json()["id"]
    r = await c.post(f"/host/listings/{draft_id}/publish", headers=h)
    assert r.status_code == 400 and r.json()["error"]["code"] == "incomplete_listing"

    r = await c.post("/host/listings", json=GOOD, headers=h)
    lid = r.json()["id"]
    assert (await c.post(f"/host/listings/{lid}/publish", headers=h)).json()["status"] == "published"
    other = await c.post("/host/listings", json=GOOD | {"title": "City loft", "city": "Porto", "base_price": 8000,
                                                      "amenities": ["wifi"], "lat": 41.1, "lng": -8.6}, headers=h)
    await c.post(f"/host/listings/{other.json()['id']}/publish", headers=h)

    res = (await c.get("/listings")).json()
    assert res["total"] == 2 and res["items"][0]["host_slug"] == "seaside"
    assert (await c.get("/listings", params={"city": "lisbon"})).json()["total"] == 1
    assert (await c.get("/listings", params={"amenities": "wifi,sea_view"})).json()["total"] == 1
    assert (await c.get("/listings", params={"max_price": 9000})).json()["items"][0]["city"] == "Porto"
    assert (await c.get("/listings", params={"guests": 5})).json()["total"] == 0
    assert (await c.get("/listings", params={"bbox": "-9.5,38,-9,39"})).json()["total"] == 1
    assert (await c.get("/listings", params={"tenant": "seaside", "sort": "price_asc"})).json()["items"][0]["base_price"] == 8000

    UNAVAILABLE.add(lid)
    try:
        res = (await c.get("/listings", params={"check_in": "2027-03-01", "check_out": "2027-03-04"})).json()
        assert [i["title"] for i in res["items"]] == ["City loft"]
    finally:
        UNAVAILABLE.clear()

    # drafts are not public; pause hides from search
    assert (await c.get(f"/listings/{draft_id}")).status_code == 404
    await c.post(f"/host/listings/{lid}/pause", headers=h)
    assert (await c.get("/listings")).json()["total"] == 1

    await relay_once(app.state.db, app.state.bus)
    types = [e["type"] for e in app.state.bus.published]
    assert types.count("listing.published") == 2 and "listing.paused" in types
    pub = next(e for e in app.state.bus.published if e["type"] == "listing.published")
    assert pub["data"]["base_price"] == 12000 and pub["data"]["tenant_id"] == str(TENANT)


async def test_tenant_isolation_and_roles(ctx):
    app, c = ctx
    lid = (await c.post("/host/listings", json=GOOD, headers=bearer(token()))).json()["id"]
    other_tenant = bearer(token(tenant=uuid.uuid4()))
    assert (await c.get(f"/host/listings/{lid}", headers=other_tenant)).status_code == 404
    assert (await c.patch(f"/host/listings/{lid}", json={"title": "Mine now"}, headers=other_tenant)).status_code == 404
    front_desk = bearer(token(role="front_desk"))
    assert (await c.get(f"/host/listings/{lid}", headers=front_desk)).status_code == 200
    assert (await c.patch(f"/host/listings/{lid}", json={"title": "Nope"}, headers=front_desk)).status_code == 403
    guest = bearer(create_access_token(Principal(user_id=uuid.uuid4(), email="g@example.com"), S.jwt_secret, S.jwt_issuer, 60))
    assert (await c.get("/host/listings", headers=guest)).status_code == 403


async def test_plan_limit_and_suspension(ctx):
    app, c = ctx
    await tenant_event(app, max_listings=1)
    h = bearer(token())
    lid = (await c.post("/host/listings", json=GOOD, headers=h)).json()["id"]
    r = await c.post("/host/listings", json=GOOD, headers=h)
    assert r.status_code == 403 and r.json()["error"]["code"] == "plan_limit"
    await c.post(f"/host/listings/{lid}/publish", headers=h)
    assert (await c.get("/listings")).json()["total"] == 1
    await tenant_event(app, status="suspended", max_listings=1)
    assert (await c.get("/listings")).json()["total"] == 0
    assert (await c.get(f"/listings/{lid}")).status_code == 404


async def test_wishlist(ctx):
    app, c = ctx
    h = bearer(token())
    lid = (await c.post("/host/listings", json=GOOD, headers=h)).json()["id"]
    await c.post(f"/host/listings/{lid}/publish", headers=h)
    guest = bearer(create_access_token(Principal(user_id=uuid.uuid4(), email="g@example.com"), S.jwt_secret, S.jwt_issuer, 60))
    assert (await c.put(f"/me/wishlist/{lid}", headers=guest)).status_code == 204
    assert (await c.put(f"/me/wishlist/{lid}", headers=guest)).status_code == 204  # idempotent
    assert len((await c.get("/me/wishlist", headers=guest)).json()) == 1
    await c.delete(f"/me/wishlist/{lid}", headers=guest)
    assert (await c.get("/me/wishlist", headers=guest)).json() == []


async def test_reviews(ctx):
    app, c = ctx
    h = bearer(token())
    lid = (await c.post("/host/listings", json=GOOD, headers=h)).json()["id"]
    await c.post(f"/host/listings/{lid}/publish", headers=h)
    guest_id = uuid.uuid4()
    guest = bearer(create_access_token(Principal(user_id=guest_id, email="g@example.com", name="Ana Silva"), S.jwt_secret, S.jwt_issuer, 60))
    bid = str(uuid.uuid4())
    BOOKINGS[bid] = {"guest_id": str(guest_id), "listing_id": lid, "status": "confirmed", "check_in": "2026-11-02"}
    review = {"booking_id": bid, "rating": 5, "body": "Lovely light and a very kind host."}
    try:
        r = await c.post(f"/listings/{lid}/reviews", json=review, headers=guest)
        assert r.status_code == 409  # not checked out yet
        BOOKINGS[bid]["status"] = "completed"
        stranger = bearer(create_access_token(Principal(user_id=uuid.uuid4(), email="x@example.com"), S.jwt_secret, S.jwt_issuer, 60))
        assert (await c.post(f"/listings/{lid}/reviews", json=review, headers=stranger)).status_code == 403
        r = await c.post(f"/listings/{lid}/reviews", json=review, headers=guest)
        assert r.status_code == 201 and r.json()["author_name"] == "Ana" and r.json()["stayed_on"] == "2026-11"
        assert (await c.post(f"/listings/{lid}/reviews", json=review, headers=guest)).status_code == 409  # one per stay
    finally:
        BOOKINGS.clear()

    history = [{"author_name": "Tom", "rating": 4, "body": "Great base for exploring the old town.", "stayed_on": "2026-05",
                "cleanliness": 4, "location": 5}]
    assert (await c.post(f"/admin/listings/{lid}/reviews/import", json=history, headers=guest)).status_code == 403
    admin = bearer(create_access_token(Principal(user_id=uuid.uuid4(), email="a@example.com", platform_role="platform_admin"),
                                       S.jwt_secret, S.jwt_issuer, 60))
    assert (await c.post(f"/admin/listings/{lid}/reviews/import", json=history, headers=admin)).status_code == 201
    page = (await c.get(f"/listings/{lid}/reviews")).json()
    assert page["rating_count"] == 2 and page["rating_avg"] == 4.5 and page["items"][0]["author_name"] == "Ana"
    assert page["categories"] == {"cleanliness": 4.0, "location": 5.0} and page["distribution"] == {"5": 1, "4": 1, "3": 0, "2": 0, "1": 0}
    assert (await c.get(f"/listings/{lid}")).json()["rating_count"] == 2
    await c.delete(f"/admin/listings/{lid}/reviews/imported", headers=admin)
    assert (await c.get(f"/listings/{lid}/reviews")).json()["rating_avg"] == 5
