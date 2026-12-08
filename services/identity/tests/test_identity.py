import pytest
from identity_service.main import create_app
from identity_service.settings import Settings
from platform_common.events import relay_once
from platform_common.testing import bearer, database_url_for_tests, reset_database, running


@pytest.fixture
async def ctx():
    url = database_url_for_tests("identity")
    await reset_database(url)
    app = create_app(Settings(database_url=url), run_background=False)
    async with running(app) as client:
        yield app, client


async def register(client, email="host@example.com", name="Hana Host"):
    r = await client.post("/auth/register", json={"email": email, "password": "s3cret-pass", "full_name": name})
    assert r.status_code == 201, r.text
    return r.json()["access_token"]


async def test_register_login_me(ctx):
    _, c = ctx
    await register(c)
    r = await c.post("/auth/register", json={"email": "HOST@example.com", "password": "s3cret-pass", "full_name": "x"})
    assert r.status_code == 409
    r = await c.post("/auth/login", json={"email": "host@example.com", "password": "wrong-pass"})
    assert r.status_code == 401
    r = await c.post("/auth/login", json={"email": "host@example.com", "password": "s3cret-pass"})
    token = r.json()["access_token"]
    me = (await c.get("/me", headers=bearer(token))).json()
    assert me["email"] == "host@example.com" and me["memberships"] == []
    assert (await c.get("/me")).status_code == 401


async def test_tenant_onboarding_members_and_events(ctx):
    app, c = ctx
    token = await register(c)
    r = await c.post("/tenants", json={"name": "Seaside Stays", "slug": "seaside", "business_type": "host"}, headers=bearer(token))
    assert r.status_code == 201, r.text
    owner_token = r.json()["access_token"]
    tenant_id = r.json()["tenant"]["id"]
    assert r.json()["tenant"]["trial_ends_at"]

    # duplicate slug
    r = await c.post("/tenants", json={"name": "Other", "slug": "seaside"}, headers=bearer(token))
    assert r.status_code == 409

    # branding update, public profile
    r = await c.patch("/tenants/current", json={"branding": {"primary_color": "#123456", "accent_color": "#ABCDEF", "tagline": "Sea views"}},
                      headers=bearer(owner_token))
    assert r.status_code == 200 and r.json()["branding"]["primary_color"] == "#123456"
    assert (await c.get("/public/tenants/seaside")).json()["branding"]["tagline"] == "Sea views"

    # staff invite + role checks
    staff_token = await register(c, "staff@example.com", "Sam Staff")
    r = await c.post("/tenants/current/members", json={"email": "staff@example.com", "role": "front_desk"}, headers=bearer(owner_token))
    assert r.status_code == 201
    r = await c.post("/auth/switch-tenant", json={"tenant_id": tenant_id}, headers=bearer(staff_token))
    staff_scoped = r.json()["access_token"]
    assert r.json()["tenant_role"] == "front_desk"
    assert (await c.patch("/tenants/current", json={"name": "Hacked"}, headers=bearer(staff_scoped))).status_code == 403
    assert len((await c.get("/tenants/current/members", headers=bearer(staff_scoped))).json()) == 2

    # Starter plan allows 2 staff
    await register(c, "third@example.com", "Third")
    r = await c.post("/tenants/current/members", json={"email": "third@example.com", "role": "housekeeping"}, headers=bearer(owner_token))
    assert r.status_code == 403 and r.json()["error"]["code"] == "plan_limit"
    assert (await c.post("/tenants/current/plan", json={"plan_code": "growth"}, headers=bearer(owner_token))).status_code == 200
    r = await c.post("/tenants/current/members", json={"email": "third@example.com", "role": "housekeeping"}, headers=bearer(owner_token))
    assert r.status_code == 201

    # outbox -> bus
    assert await relay_once(app.state.db, app.state.bus) >= 3
    types = [e["type"] for e in app.state.bus.published]
    assert "tenant.created" in types and "tenant.updated" in types
    created = next(e for e in app.state.bus.published if e["type"] == "tenant.created")
    assert created["data"]["max_listings"] == 3 and created["data"]["slug"] == "seaside"


async def test_non_member_cannot_switch(ctx):
    _, c = ctx
    t1 = await register(c, "a@example.com")
    r = await c.post("/tenants", json={"name": "A Co", "slug": "a-co"}, headers=bearer(t1))
    tid = r.json()["tenant"]["id"]
    t2 = await register(c, "b@example.com")
    assert (await c.post("/auth/switch-tenant", json={"tenant_id": tid}, headers=bearer(t2))).status_code == 403


async def test_platform_admin_suspends_tenant(ctx):
    _, c = ctx
    t = await register(c)
    tid = (await c.post("/tenants", json={"name": "Shady", "slug": "shady"}, headers=bearer(t))).json()["tenant"]["id"]
    assert (await c.get("/admin/tenants", headers=bearer(t))).status_code == 403
    admin = (await c.post("/auth/login", json={"email": "admin@xactnest.app", "password": "admin12345"})).json()["access_token"]
    r = await c.post(f"/admin/tenants/{tid}/status", json={"status": "suspended", "reason": "fraud"}, headers=bearer(admin))
    assert r.json()["status"] == "suspended"
    assert (await c.get("/public/tenants/shady")).status_code == 404
    assert (await c.post("/auth/switch-tenant", json={"tenant_id": tid}, headers=bearer(t))).status_code == 403
    stats = (await c.get("/admin/stats", headers=bearer(admin))).json()
    assert stats["suspended_tenants"] == 1
