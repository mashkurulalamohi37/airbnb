import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, Request
from platform_common.app_factory import Session
from platform_common.db import utcnow
from platform_common.errors import Conflict, DomainError, Forbidden, NotFound, Unauthorized
from platform_common.events import emit
from platform_common.security import (
    CurrentPrincipal,
    PlatformAdmin,
    Principal,
    create_access_token,
    hash_password,
    require_tenant_role,
    verify_password,
)
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from .models import AuditLog, Membership, Plan, Tenant, User
from .schemas import (
    LoginIn,
    MemberIn,
    MemberOut,
    MembershipOut,
    MeOut,
    PlanChangeIn,
    PlanOut,
    PublicTenantOut,
    RegisterIn,
    SwitchTenantIn,
    TenantCreateIn,
    TenantOut,
    TenantStatusIn,
    TenantUpdateIn,
    TenantWithTokenOut,
    TokenOut,
    UpdateMeIn,
    UserOut,
)

router = APIRouter()
SOURCE = "identity"


def _token(request: Request, user: User, tenant_id: uuid.UUID | None = None, role: str | None = None) -> str:
    s = request.app.state.settings
    p = Principal(user_id=user.id, email=user.email, name=user.full_name, platform_role=user.platform_role,
                  tenant_id=tenant_id, tenant_role=role)
    return create_access_token(p, s.jwt_secret, s.jwt_issuer, s.jwt_ttl_minutes)


async def _membership(session, user_id, tenant_id) -> Membership:
    m = (await session.execute(select(Membership).where(Membership.user_id == user_id, Membership.tenant_id == tenant_id))).scalar_one_or_none()
    if m is None:
        raise Forbidden("You are not a member of that business")
    if m.tenant.status != "active":
        raise Forbidden("That business workspace is suspended")
    return m


def tenant_event(t: Tenant, plan: Plan | None = None) -> dict:
    data = {"tenant_id": t.id, "name": t.name, "slug": t.slug, "status": t.status, "plan_code": t.plan_code,
            "branding": t.branding, "business_type": t.business_type, "custom_domain": t.custom_domain}
    if plan:
        data["max_listings"] = plan.max_listings
        data["features"] = plan.features
    return data


# ---------- auth ----------

@router.post("/auth/register", response_model=TokenOut, status_code=201, tags=["auth"])
async def register(body: RegisterIn, request: Request, session: Session):
    user = User(email=body.email.lower(), password_hash=hash_password(body.password), full_name=body.full_name)
    session.add(user)
    try:
        await session.flush()
    except IntegrityError:
        raise Conflict("An account with that email already exists")
    emit(session, "user.registered", {"user_id": user.id, "email": user.email, "full_name": user.full_name}, SOURCE)
    await session.commit()
    return TokenOut(access_token=_token(request, user), user=UserOut.model_validate(user))


@router.post("/auth/login", response_model=TokenOut, tags=["auth"])
async def login(body: LoginIn, request: Request, session: Session):
    user = (await session.execute(select(User).where(User.email == body.email.lower()))).scalar_one_or_none()
    if not user or not verify_password(body.password, user.password_hash):
        raise Unauthorized("Email or password is incorrect")
    if user.status != "active":
        raise Forbidden("This account is suspended")
    role = None
    if body.tenant_id:
        role = (await _membership(session, user.id, body.tenant_id)).role
    return TokenOut(access_token=_token(request, user, body.tenant_id, role), user=UserOut.model_validate(user),
                    tenant_id=body.tenant_id, tenant_role=role)


@router.post("/auth/switch-tenant", response_model=TokenOut, tags=["auth"])
async def switch_tenant(body: SwitchTenantIn, p: CurrentPrincipal, request: Request, session: Session):
    user = await session.get(User, p.user_id)
    if not user:
        raise Unauthorized("Unknown user")
    role = None
    if body.tenant_id:
        role = (await _membership(session, user.id, body.tenant_id)).role
    return TokenOut(access_token=_token(request, user, body.tenant_id, role), user=UserOut.model_validate(user),
                    tenant_id=body.tenant_id, tenant_role=role)


@router.get("/me", response_model=MeOut, tags=["auth"])
async def me(p: CurrentPrincipal, session: Session):
    user = await session.get(User, p.user_id)
    if not user:
        raise Unauthorized("Unknown user")
    return MeOut(
        **UserOut.model_validate(user).model_dump(),
        memberships=[MembershipOut(tenant_id=m.tenant_id, tenant_name=m.tenant.name, tenant_slug=m.tenant.slug, role=m.role)
                     for m in user.memberships],
        active_tenant_id=p.tenant_id,
        active_role=p.tenant_role,
    )


@router.patch("/me", response_model=UserOut, tags=["auth"])
async def update_me(body: UpdateMeIn, p: CurrentPrincipal, session: Session):
    user = await session.get(User, p.user_id)
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(user, k, v)
    await session.commit()
    return UserOut.model_validate(user)


# ---------- plans & tenants ----------

@router.get("/plans", response_model=list[PlanOut], tags=["subscriptions"])
async def plans(session: Session):
    return (await session.execute(select(Plan).order_by(Plan.monthly_price))).scalars().all()


@router.post("/tenants", response_model=TenantWithTokenOut, status_code=201, tags=["tenants"])
async def create_tenant(body: TenantCreateIn, p: CurrentPrincipal, request: Request, session: Session):
    plan = await session.get(Plan, body.plan_code)
    if not plan:
        raise DomainError("Unknown plan")
    tenant = Tenant(name=body.name, slug=body.slug, business_type=body.business_type, plan_code=plan.code,
                    trial_ends_at=utcnow() + timedelta(days=plan.trial_days),
                    branding={"primary_color": "#0F766E", "accent_color": "#F59E0B"})
    session.add(tenant)
    try:
        await session.flush()
    except IntegrityError:
        raise Conflict("That workspace address is taken")
    session.add(Membership(user_id=p.user_id, tenant_id=tenant.id, role="owner"))
    session.add(AuditLog(actor_id=p.user_id, tenant_id=tenant.id, action="tenant.created", details={"plan": plan.code}))
    emit(session, "tenant.created", tenant_event(tenant, plan) | {"owner_id": p.user_id, "owner_email": p.email}, SOURCE)
    await session.commit()
    user = await session.get(User, p.user_id)
    return TenantWithTokenOut(tenant=TenantOut.model_validate(tenant), access_token=_token(request, user, tenant.id, "owner"))


@router.get("/public/tenants/{slug}", response_model=PublicTenantOut, tags=["tenants"])
async def public_tenant(slug: str, session: Session):
    t = (await session.execute(select(Tenant).where(Tenant.slug == slug.lower(), Tenant.status == "active"))).scalar_one_or_none()
    if not t:
        raise NotFound("No such business")
    return t


@router.get("/tenants/current", response_model=TenantOut, tags=["tenants"])
async def current_tenant(session: Session, p: Principal = Depends(require_tenant_role())):
    return await session.get(Tenant, p.tenant_id)


@router.patch("/tenants/current", response_model=TenantOut, tags=["tenants"])
async def update_tenant(body: TenantUpdateIn, session: Session, p: Principal = Depends(require_tenant_role("owner", "admin"))):
    t = await session.get(Tenant, p.tenant_id)
    data = body.model_dump(exclude_none=True)
    if "branding" in data:
        t.branding = data.pop("branding")
    for k, v in data.items():
        setattr(t, k, v)
    session.add(AuditLog(actor_id=p.user_id, tenant_id=t.id, action="tenant.updated", details=body.model_dump(exclude_none=True, mode="json")))
    emit(session, "tenant.updated", tenant_event(t, await session.get(Plan, t.plan_code)), SOURCE)
    try:
        await session.commit()
    except IntegrityError:
        raise Conflict("That custom domain is already in use")
    return t


@router.post("/tenants/current/plan", response_model=TenantOut, tags=["subscriptions"])
async def change_plan(body: PlanChangeIn, session: Session, p: Principal = Depends(require_tenant_role("owner"))):
    plan = await session.get(Plan, body.plan_code)
    if not plan:
        raise DomainError("Unknown plan")
    t = await session.get(Tenant, p.tenant_id)
    old = t.plan_code
    t.plan_code = plan.code
    session.add(AuditLog(actor_id=p.user_id, tenant_id=t.id, action="tenant.plan_changed", details={"from": old, "to": plan.code}))
    emit(session, "tenant.updated", tenant_event(t, plan), SOURCE)
    await session.commit()
    return t


@router.get("/tenants/current/members", response_model=list[MemberOut], tags=["tenants"])
async def members(session: Session, p: Principal = Depends(require_tenant_role())):
    rows = (await session.execute(select(Membership).where(Membership.tenant_id == p.tenant_id))).scalars().all()
    return [MemberOut(user_id=m.user_id, email=m.user.email, full_name=m.user.full_name, role=m.role) for m in rows]


@router.post("/tenants/current/members", response_model=MemberOut, status_code=201, tags=["tenants"])
async def add_member(body: MemberIn, session: Session, p: Principal = Depends(require_tenant_role("owner", "admin"))):
    user = (await session.execute(select(User).where(User.email == body.email.lower()))).scalar_one_or_none()
    if not user:
        raise NotFound("Ask them to create an account first, then invite them")
    t = await session.get(Tenant, p.tenant_id)
    plan = await session.get(Plan, t.plan_code)
    count = (await session.execute(select(func.count()).select_from(Membership).where(Membership.tenant_id == t.id))).scalar_one()
    if count >= plan.max_staff:
        raise Forbidden(f"Your {plan.name} plan allows {plan.max_staff} team members. Upgrade to add more.", code="plan_limit")
    m = Membership(user_id=user.id, tenant_id=t.id, role=body.role)
    session.add(m)
    try:
        await session.flush()
    except IntegrityError:
        raise Conflict("Already a member")
    session.add(AuditLog(actor_id=p.user_id, tenant_id=t.id, action="member.added", details={"user_id": str(user.id), "role": body.role}))
    await session.commit()
    return MemberOut(user_id=user.id, email=user.email, full_name=user.full_name, role=m.role)


@router.delete("/tenants/current/members/{user_id}", status_code=204, tags=["tenants"])
async def remove_member(user_id: uuid.UUID, session: Session, p: Principal = Depends(require_tenant_role("owner", "admin"))):
    m = (await session.execute(select(Membership).where(Membership.tenant_id == p.tenant_id, Membership.user_id == user_id))).scalar_one_or_none()
    if not m:
        raise NotFound("Not a member")
    if m.role == "owner":
        raise Forbidden("The owner cannot be removed")
    await session.delete(m)
    session.add(AuditLog(actor_id=p.user_id, tenant_id=p.tenant_id, action="member.removed", details={"user_id": str(user_id)}))
    await session.commit()


# ---------- platform admin ----------

@router.get("/admin/tenants", response_model=list[TenantOut], tags=["admin"])
async def admin_tenants(_: PlatformAdmin, session: Session, status: str | None = None):
    q = select(Tenant).order_by(Tenant.created_at.desc())
    if status:
        q = q.where(Tenant.status == status)
    return (await session.execute(q)).scalars().all()


@router.post("/admin/tenants/{tenant_id}/status", response_model=TenantOut, tags=["admin"])
async def admin_set_status(tenant_id: uuid.UUID, body: TenantStatusIn, p: PlatformAdmin, session: Session):
    t = await session.get(Tenant, tenant_id)
    if not t:
        raise NotFound("No such tenant")
    t.status = body.status
    session.add(AuditLog(actor_id=p.user_id, tenant_id=t.id, action=f"tenant.{body.status}", details={"reason": body.reason}))
    emit(session, "tenant.updated", tenant_event(t, await session.get(Plan, t.plan_code)), SOURCE)
    await session.commit()
    return t


@router.get("/admin/stats", tags=["admin"])
async def admin_stats(_: PlatformAdmin, session: Session):
    async def count(model, *where):
        return (await session.execute(select(func.count()).select_from(model).where(*where))).scalar_one()

    return {
        "users": await count(User),
        "tenants": await count(Tenant),
        "active_tenants": await count(Tenant, Tenant.status == "active"),
        "suspended_tenants": await count(Tenant, Tenant.status == "suspended"),
    }


@router.get("/admin/audit-logs", tags=["admin"])
async def admin_audit(_: PlatformAdmin, session: Session, limit: int = 100):
    rows = (await session.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(limit, 500)))).scalars().all()
    return [{"id": r.id, "actor_id": r.actor_id, "tenant_id": r.tenant_id, "action": r.action, "details": r.details,
             "created_at": r.created_at} for r in rows]
