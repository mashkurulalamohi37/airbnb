import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query, Request
from platform_common.app_factory import Session
from platform_common.db import utcnow
from platform_common.errors import Conflict, DomainError, Forbidden, NotFound
from platform_common.events import emit
from platform_common.security import HOST_MANAGE_ROLES, CurrentPrincipal, Principal, require_internal, require_tenant_role
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError

from .models import AMENITIES, PROPERTY_TYPES, REVIEW_CATEGORIES, Listing, Review, TenantProjection, WishlistItem
from .schemas import (
    HostListingOut,
    ListingCreate,
    ListingUpdate,
    PublicListingOut,
    ReviewCreate,
    ReviewImport,
    ReviewOut,
    ReviewPage,
    SearchPage,
)

router = APIRouter()
SOURCE = "catalog"
host_writer = require_tenant_role(*HOST_MANAGE_ROLES)
host_reader = require_tenant_role()


def listing_event(l: Listing) -> dict:
    """Snapshot that booking keeps as its bookable-listing projection."""
    return {
        "listing_id": l.id, "tenant_id": l.tenant_id, "title": l.title, "status": l.status, "max_guests": l.max_guests,
        "base_price": l.base_price, "cleaning_fee": l.cleaning_fee, "currency": l.currency,
        "cancellation_policy": l.cancellation_policy, "city": l.city, "country": l.country,
        "photo_url": (l.photos[0]["url"] if l.photos else None), "check_in_time": l.check_in_time,
        "check_out_time": l.check_out_time,
    }


async def _host_listing(session, p: Principal, listing_id: uuid.UUID) -> Listing:
    l = await session.get(Listing, listing_id)
    if not l or l.tenant_id != p.tenant_id:
        raise NotFound("Listing not found")
    return l


@router.get("/meta", tags=["catalog"])
async def meta():
    return {"property_types": PROPERTY_TYPES, "amenities": AMENITIES, "cancellation_policies": ["flexible", "moderate", "strict"]}


# ---------- host ----------

@router.get("/host/listings", response_model=list[HostListingOut], tags=["host"])
async def host_listings(session: Session, p: Principal = Depends(host_reader), status: str | None = None):
    q = select(Listing).where(Listing.tenant_id == p.tenant_id).order_by(Listing.created_at.desc())
    if status:
        q = q.where(Listing.status == status)
    return (await session.execute(q)).scalars().all()


@router.post("/host/listings", response_model=HostListingOut, status_code=201, tags=["host"])
async def create_listing(body: ListingCreate, request: Request, session: Session, p: Principal = Depends(host_writer)):
    tenant = await session.get(TenantProjection, p.tenant_id)
    if tenant and tenant.status != "active":
        raise Forbidden("This workspace is suspended")
    limit = tenant.max_listings if tenant else request.app.state.settings.default_max_listings
    used = (await session.execute(select(func.count()).select_from(Listing)
                                  .where(Listing.tenant_id == p.tenant_id, Listing.status != "archived"))).scalar_one()
    if used >= limit:
        raise Forbidden(f"Your plan allows {limit} active listings. Upgrade or archive one first.", code="plan_limit")
    data = body.model_dump(exclude_none=True)
    data["photos"] = [ph if isinstance(ph, dict) else ph.model_dump() for ph in data.get("photos", [])]
    l = Listing(tenant_id=p.tenant_id, **data)
    session.add(l)
    await session.commit()
    return l


@router.get("/host/listings/{listing_id}", response_model=HostListingOut, tags=["host"])
async def host_get(listing_id: uuid.UUID, session: Session, p: Principal = Depends(host_reader)):
    return await _host_listing(session, p, listing_id)


@router.patch("/host/listings/{listing_id}", response_model=HostListingOut, tags=["host"])
async def update_listing(listing_id: uuid.UUID, body: ListingUpdate, session: Session, p: Principal = Depends(host_writer)):
    l = await _host_listing(session, p, listing_id)
    if l.status == "archived":
        raise Conflict("Archived listings cannot be edited")
    data = body.model_dump(exclude_none=True)
    if "photos" in data:
        data["photos"] = [ph if isinstance(ph, dict) else ph.model_dump() for ph in data["photos"]]
    for k, v in data.items():
        setattr(l, k, v)
    if l.status in ("published", "paused"):
        emit(session, "listing.updated", listing_event(l), SOURCE)
    await session.commit()
    return l


def _publish_problems(l: Listing) -> list[str]:
    problems = []
    if len(l.description or "") < 20:
        problems.append("description (at least 20 characters)")
    if not l.city or not l.country:
        problems.append("city and country")
    if l.base_price <= 0:
        problems.append("nightly price")
    return problems


@router.post("/host/listings/{listing_id}/{action}", response_model=HostListingOut, tags=["host"])
async def listing_action(listing_id: uuid.UUID, action: str, session: Session, p: Principal = Depends(host_writer)):
    l = await _host_listing(session, p, listing_id)
    allowed = {
        "publish": {"draft", "paused"},
        "pause": {"published"},
        "archive": {"draft", "published", "paused"},
    }
    if action not in allowed:
        raise NotFound("Unknown action")
    if l.status not in allowed[action]:
        raise Conflict(f"Cannot {action} a {l.status} listing")
    if action == "publish":
        problems = _publish_problems(l)
        if problems:
            raise DomainError("Add before publishing: " + ", ".join(problems), code="incomplete_listing")
        tenant = await session.get(TenantProjection, p.tenant_id)
        if tenant and tenant.status != "active":
            raise Forbidden("This workspace is suspended")
        l.status = "published"
        l.published_at = l.published_at or utcnow()
        emit(session, "listing.published", listing_event(l), SOURCE)
    elif action == "pause":
        l.status = "paused"
        emit(session, "listing.paused", listing_event(l), SOURCE)
    else:
        l.status = "archived"
        emit(session, "listing.archived", listing_event(l), SOURCE)
    await session.commit()
    return l


# ---------- public ----------

def _public(l: Listing, t: TenantProjection | None) -> PublicListingOut:
    out = PublicListingOut.model_validate(l)
    if t:
        out.host_name, out.host_slug = t.name, t.slug
    return out


async def _available_ids(request: Request, ids: list[uuid.UUID], check_in: date, check_out: date, guests: int | None) -> set[str]:
    client = request.app.state.clients["booking"]
    r = await client.post("/internal/availability", json={
        "listing_ids": [str(i) for i in ids], "check_in": check_in.isoformat(), "check_out": check_out.isoformat()})
    if r.status_code != 200:
        raise DomainError("Availability is temporarily unavailable, try again shortly", code="availability_unavailable")
    return set(r.json()["available"])


@router.get("/listings", response_model=SearchPage, tags=["search"])
async def search(
    request: Request,
    session: Session,
    q: str | None = None,
    city: str | None = None,
    guests: int | None = Query(default=None, ge=1),
    min_price: int | None = None,
    max_price: int | None = None,
    property_type: str | None = None,
    amenities: str | None = Query(default=None, description="Comma separated"),
    tenant: str | None = Query(default=None, description="Tenant slug, for branded sites"),
    check_in: date | None = None,
    check_out: date | None = None,
    bbox: str | None = Query(default=None, description="minLng,minLat,maxLng,maxLat"),
    sort: str = Query(default="recommended", pattern="^(recommended|price_asc|price_desc|rating|newest)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=100),
):
    stmt = (select(Listing, TenantProjection)
            .join(TenantProjection, TenantProjection.tenant_id == Listing.tenant_id, isouter=True)
            .where(Listing.status == "published")
            .where((TenantProjection.status.is_(None)) | (TenantProjection.status == "active")))
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(func.lower(Listing.title).like(like) | func.lower(Listing.city).like(like)
                          | func.lower(Listing.country).like(like) | func.lower(Listing.description).like(like))
    if city:
        stmt = stmt.where(func.lower(Listing.city) == city.lower())
    if guests:
        stmt = stmt.where(Listing.max_guests >= guests)
    if min_price is not None:
        stmt = stmt.where(Listing.base_price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Listing.base_price <= max_price)
    if property_type:
        stmt = stmt.where(Listing.property_type == property_type)
    if tenant:
        stmt = stmt.where(TenantProjection.slug == tenant.lower())
    if bbox:
        try:
            min_lng, min_lat, max_lng, max_lat = (float(x) for x in bbox.split(","))
        except ValueError:
            raise DomainError("bbox must be minLng,minLat,maxLng,maxLat")
        stmt = stmt.where(Listing.lat.between(min_lat, max_lat), Listing.lng.between(min_lng, max_lng))
    order = {
        "price_asc": Listing.base_price.asc(), "price_desc": Listing.base_price.desc(),
        "rating": Listing.rating_avg.desc(), "newest": Listing.published_at.desc(),
        "recommended": (Listing.rating_avg * case((Listing.rating_count > 20, 20), else_=Listing.rating_count)).desc(),
    }[sort]
    rows = (await session.execute(stmt.order_by(order, Listing.id))).all()
    if amenities:
        wanted = {a.strip() for a in amenities.split(",") if a.strip()}
        rows = [r for r in rows if wanted.issubset(set(r[0].amenities or []))]
    if check_in and check_out:
        if check_out <= check_in:
            raise DomainError("check_out must be after check_in")
        if rows:
            ok = await _available_ids(request, [r[0].id for r in rows], check_in, check_out, guests)
            rows = [r for r in rows if str(r[0].id) in ok]
    if sort == "recommended":
        # Listings with photos convert far better, so they rank first (stable: rating order kept within each group).
        rows = sorted(rows, key=lambda r: not r[0].photos)
    total = len(rows)
    start = (page - 1) * page_size
    return SearchPage(items=[_public(l, t) for l, t in rows[start:start + page_size]], total=total, page=page, page_size=page_size)


@router.get("/listings/{listing_id}", response_model=PublicListingOut, tags=["search"])
async def get_listing(listing_id: uuid.UUID, session: Session):
    l = await session.get(Listing, listing_id)
    if not l or l.status != "published":
        raise NotFound("Listing not found")
    t = await session.get(TenantProjection, l.tenant_id)
    if t and t.status != "active":
        raise NotFound("Listing not found")
    return _public(l, t)


# ---------- wishlist ----------

@router.get("/me/wishlist", response_model=list[PublicListingOut], tags=["wishlist"])
async def wishlist(p: CurrentPrincipal, session: Session):
    rows = (await session.execute(
        select(Listing, TenantProjection)
        .join(WishlistItem, WishlistItem.listing_id == Listing.id)
        .join(TenantProjection, TenantProjection.tenant_id == Listing.tenant_id, isouter=True)
        .where(WishlistItem.user_id == p.user_id, Listing.status == "published")
        .order_by(WishlistItem.created_at.desc()))).all()
    return [_public(l, t) for l, t in rows]


@router.put("/me/wishlist/{listing_id}", status_code=204, tags=["wishlist"])
async def add_wishlist(listing_id: uuid.UUID, p: CurrentPrincipal, session: Session):
    if not await session.get(Listing, listing_id):
        raise NotFound("Listing not found")
    session.add(WishlistItem(user_id=p.user_id, listing_id=listing_id))
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()


@router.delete("/me/wishlist/{listing_id}", status_code=204, tags=["wishlist"])
async def remove_wishlist(listing_id: uuid.UUID, p: CurrentPrincipal, session: Session):
    item = (await session.execute(select(WishlistItem).where(WishlistItem.user_id == p.user_id,
                                                             WishlistItem.listing_id == listing_id))).scalar_one_or_none()
    if item:
        await session.delete(item)
        await session.commit()


# ---------- internal ----------

@router.get("/internal/listings/{listing_id}", response_model=HostListingOut, tags=["internal"], dependencies=[Depends(require_internal)])
async def internal_listing(listing_id: uuid.UUID, session: Session):
    l = await session.get(Listing, listing_id)
    if not l:
        raise NotFound("Listing not found")
    return l


# --- reviews -------------------------------------------------------------------------------------------------

async def _refresh_rating(session, listing: Listing) -> None:
    avg, count = (await session.execute(select(func.avg(Review.rating), func.count()).where(Review.listing_id == listing.id))).one()
    listing.rating_avg, listing.rating_count = round(float(avg or 0), 2), int(count)


@router.get("/listings/{listing_id}/reviews", response_model=ReviewPage, tags=["reviews"])
async def list_reviews(listing_id: uuid.UUID, session: Session, limit: int = Query(default=20, ge=1, le=100)):
    l = await session.get(Listing, listing_id)
    if not l or l.status != "published":
        raise NotFound("Listing not found")
    rows = (await session.execute(select(Review).where(Review.listing_id == listing_id)
                                  .order_by(Review.stayed_on.desc(), Review.created_at.desc()).limit(limit))).scalars().all()
    cols = [func.avg(getattr(Review, c)) for c in REVIEW_CATEGORIES]
    avgs = (await session.execute(select(*cols).where(Review.listing_id == listing_id))).one()
    categories = {c: round(float(v), 1) for c, v in zip(REVIEW_CATEGORIES, avgs, strict=True) if v is not None}
    dist = dict((await session.execute(select(Review.rating, func.count()).where(Review.listing_id == listing_id)
                                       .group_by(Review.rating))).all())
    return ReviewPage(items=rows, total=l.rating_count, rating_avg=l.rating_avg, rating_count=l.rating_count,
                      categories=categories, distribution={n: int(dist.get(n, 0)) for n in range(5, 0, -1)})


@router.post("/listings/{listing_id}/reviews", response_model=ReviewOut, status_code=201, tags=["reviews"])
async def create_review(listing_id: uuid.UUID, body: ReviewCreate, request: Request, p: CurrentPrincipal, session: Session):
    """Guests review a stay once it is completed (checked out). One review per booking."""
    l = await session.get(Listing, listing_id)
    if not l:
        raise NotFound("Listing not found")
    r = await request.app.state.clients["booking"].get(f"/internal/bookings/{body.booking_id}")
    if r.status_code == 404:
        raise NotFound("Booking not found")
    if r.status_code != 200:
        raise DomainError("Reviews are temporarily unavailable, try again shortly", code="booking_unavailable")
    b = r.json()
    if b["guest_id"] != str(p.user_id) or b["listing_id"] != str(listing_id):
        raise Forbidden("You can only review your own stays")
    if b["status"] != "completed":
        raise Conflict("You can review a stay after you check out")
    review = Review(tenant_id=l.tenant_id, listing_id=l.id, booking_id=body.booking_id, author_id=p.user_id,
                    author_name=(p.name or "Guest").split(" ")[0], rating=body.rating, body=body.body.strip(),
                    stayed_on=b["check_in"][:7], **body.model_dump(include=set(REVIEW_CATEGORIES)))
    session.add(review)
    try:
        await session.flush()
    except IntegrityError:
        raise Conflict("This stay already has a review") from None
    await _refresh_rating(session, l)
    await session.commit()
    return review


@router.post("/admin/listings/{listing_id}/reviews/import", response_model=list[ReviewOut], status_code=201, tags=["admin"])
async def import_reviews(listing_id: uuid.UUID, body: list[ReviewImport], p: CurrentPrincipal, session: Session):
    """Platform admins bring over a host's review history from another channel when they migrate."""
    if not p.is_platform_admin:
        raise Forbidden("Platform administrators only")
    l = await session.get(Listing, listing_id)
    if not l:
        raise NotFound("Listing not found")
    rows = [Review(tenant_id=l.tenant_id, listing_id=l.id, source="imported", **item.model_dump()) for item in body]
    session.add_all(rows)
    await session.flush()
    await _refresh_rating(session, l)
    await session.commit()
    return rows


@router.delete("/admin/listings/{listing_id}/reviews/imported", status_code=204, tags=["admin"])
async def clear_imported_reviews(listing_id: uuid.UUID, p: CurrentPrincipal, session: Session):
    if not p.is_platform_admin:
        raise Forbidden("Platform administrators only")
    l = await session.get(Listing, listing_id)
    if not l:
        raise NotFound("Listing not found")
    for r in (await session.execute(select(Review).where(Review.listing_id == listing_id, Review.source == "imported"))).scalars():
        await session.delete(r)
    await session.flush()
    await _refresh_rating(session, l)
    await session.commit()
