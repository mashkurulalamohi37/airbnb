import uuid

from platform_common.events import Consumer

from .models import Listing, TenantProjection


async def on_tenant(session, event):
    d = event["data"]
    tid = uuid.UUID(d["tenant_id"])
    t = await session.get(TenantProjection, tid)
    if t is None:
        t = TenantProjection(tenant_id=tid)
        session.add(t)
    t.slug, t.name, t.status, t.branding = d["slug"], d["name"], d["status"], d.get("branding") or {}
    if d.get("max_listings") is not None:
        t.max_listings = d["max_listings"]


async def on_review(session, event):
    """trust service (later phase) publishes rating aggregates."""
    d = event["data"]
    l = await session.get(Listing, uuid.UUID(d["listing_id"]))
    if l:
        l.rating_avg, l.rating_count = d["rating_avg"], d["rating_count"]


CONSUMERS = [
    Consumer("tenants", ["tenant.created", "tenant.updated"], on_tenant),
    Consumer("ratings", ["review.aggregate_updated"], on_review),
]
