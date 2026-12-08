import hashlib
import hmac
import json
import uuid
from datetime import date

from fastapi import APIRouter, Depends, Header, Request
from platform_common.app_factory import Session
from platform_common.db import utcnow
from platform_common.errors import Conflict, DomainError, Forbidden, NotFound
from platform_common.events import emit
from platform_common.security import CurrentPrincipal, PlatformAdmin, Principal, require_tenant_role
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select

from . import ledger
from .models import LedgerEntry, PaymentIntent, Payout, TenantFeeConfig

router = APIRouter()
SOURCE = "payments"
finance_reader = require_tenant_role("owner", "admin", "finance", "manager")
finance_writer = require_tenant_role("owner", "finance")


class IntentIn(BaseModel):
    booking_id: uuid.UUID


class CardIn(BaseModel):
    number: str = Field(pattern=r"^[0-9 ]{12,23}$")
    exp_month: int = Field(ge=1, le=12)
    exp_year: int = Field(ge=2024, le=2100)
    cvc: str = Field(pattern=r"^[0-9]{3,4}$")
    name: str = Field(default="", max_length=120)


class IntentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    booking_id: uuid.UUID
    booking_code: str
    amount: int
    currency: str
    status: str
    provider: str
    card_last4: str | None
    failure_reason: str | None
    amount_refunded: int
    created_at: object


class PayoutOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    tenant_id: uuid.UUID
    amount: int
    currency: str
    status: str
    created_at: object
    paid_at: object | None


class CommissionIn(BaseModel):
    commission_pct: float = Field(ge=0, le=50)


def payment_event(i: PaymentIntent) -> dict:
    return {"payment_intent_id": i.id, "booking_id": i.booking_id, "booking_code": i.booking_code, "tenant_id": i.tenant_id,
            "guest_id": i.guest_id, "guest_email": i.guest_email, "amount": i.amount, "currency": i.currency,
            "status": i.status, "amount_refunded": i.amount_refunded}


async def commission_pct_for(session, tenant_id, settings) -> float:
    cfg = await session.get(TenantFeeConfig, tenant_id)
    return cfg.commission_pct if cfg else settings.default_commission_pct


@router.post("/payment-intents", response_model=IntentOut, status_code=201, tags=["checkout"])
async def create_intent(body: IntentIn, p: CurrentPrincipal, request: Request, session: Session,
                        idempotency_key: str | None = Header(default=None)):
    existing = (await session.execute(select(PaymentIntent).where(PaymentIntent.booking_id == body.booking_id))).scalar_one_or_none()
    if existing:
        if existing.guest_id != p.user_id:
            raise NotFound("Booking not found")
        return existing
    r = await request.app.state.clients["booking"].get(f"/internal/bookings/{body.booking_id}")
    if r.status_code == 404:
        raise NotFound("Booking not found")
    r.raise_for_status()
    b = r.json()
    if b["guest_id"] != str(p.user_id):
        raise NotFound("Booking not found")
    if b["status"] != "held":
        raise Conflict(f"This booking is {b['status']} and cannot be paid")
    s = request.app.state.settings
    pct = await commission_pct_for(session, uuid.UUID(b["tenant_id"]), s)
    commission, host = ledger.split_charge(b["total"], b["service_fee"], b["taxes"], pct)
    intent = PaymentIntent(
        tenant_id=uuid.UUID(b["tenant_id"]), booking_id=body.booking_id, booking_code=b["code"], guest_id=p.user_id,
        guest_email=b["guest_email"], check_in=date.fromisoformat(b["check_in"]), amount=b["total"], currency=b["currency"],
        service_fee=b["service_fee"], taxes=b["taxes"], commission_pct=pct, commission_amount=commission, host_amount=host,
        provider=s.payment_provider, idempotency_key=idempotency_key)
    session.add(intent)
    await session.commit()
    return intent


async def _guest_intent(session, p: Principal, intent_id) -> PaymentIntent:
    i = await session.get(PaymentIntent, intent_id)
    if not i or i.guest_id != p.user_id:
        raise NotFound("Payment not found")
    return i


@router.get("/payment-intents/{intent_id}", response_model=IntentOut, tags=["checkout"])
async def get_intent(intent_id: uuid.UUID, p: CurrentPrincipal, session: Session):
    return await _guest_intent(session, p, intent_id)


@router.post("/payment-intents/{intent_id}/confirm", response_model=IntentOut, tags=["checkout"])
async def confirm_intent(intent_id: uuid.UUID, card: CardIn, p: CurrentPrincipal, request: Request, session: Session):
    i = (await session.execute(select(PaymentIntent).where(PaymentIntent.id == intent_id).with_for_update())).scalar_one_or_none()
    if not i or i.guest_id != p.user_id:
        raise NotFound("Payment not found")
    if i.status == "succeeded":
        return i  # safe retry
    if i.status not in ("requires_payment", "failed"):
        raise Conflict(f"Payment is {i.status}")
    i.attempts += 1
    result = await request.app.state.provider.charge(
        amount=i.amount, currency=i.currency, card=card.model_dump(), idempotency_key=f"{i.id}:{i.attempts}")
    i.card_last4 = card.number.replace(" ", "")[-4:]
    if result.success:
        i.status, i.provider_ref, i.failure_reason = "succeeded", result.provider_ref, None
        ledger.post_charge(session, i)
        emit(session, "payment.succeeded", payment_event(i), SOURCE)
    else:
        i.status, i.failure_reason = "failed", result.failure_reason
        emit(session, "payment.failed", payment_event(i) | {"reason": result.failure_reason}, SOURCE)
    await session.commit()
    return i


@router.post("/webhooks/mock", tags=["webhooks"])
async def mock_webhook(request: Request, session: Session, x_signature: str = Header()):
    """Shape of a provider webhook: verify the signature, then apply the status idempotently."""
    raw = await request.body()
    expected = hmac.new(request.app.state.settings.webhook_secret.encode(), raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, x_signature):
        raise Forbidden("Bad signature")
    data = json.loads(raw)
    i = (await session.execute(select(PaymentIntent).where(PaymentIntent.provider_ref == data["provider_ref"]))).scalar_one_or_none()
    return {"received": True, "known": i is not None}


# ---------- refunds (event driven) ----------

async def refund(session, request_or_app, intent: PaymentIntent, amount: int, key: str, reason: str) -> None:
    amount = min(amount, intent.amount - intent.amount_refunded)
    if amount <= 0 or intent.status not in ("succeeded", "partially_refunded"):
        return
    provider = request_or_app.state.provider
    await provider.refund(provider_ref=intent.provider_ref, amount=amount, idempotency_key=f"{intent.id}:{key}")
    ledger.post_refund(session, intent, amount, key)
    intent.amount_refunded += amount
    intent.status = "refunded" if intent.amount_refunded >= intent.amount else "partially_refunded"
    emit(session, "payment.refunded", payment_event(intent) | {"refund_amount": amount, "reason": reason}, SOURCE)


# ---------- host finance ----------

@router.get("/host/balance", tags=["host finance"])
async def host_balance(session: Session, p: Principal = Depends(finance_reader)):
    return await ledger.host_balances(session, p.tenant_id, utcnow().date())


@router.get("/host/transactions", tags=["host finance"])
async def host_transactions(session: Session, p: Principal = Depends(finance_reader), limit: int = 200):
    rows = (await session.execute(select(LedgerEntry).where(LedgerEntry.tenant_id == p.tenant_id,
                                                            LedgerEntry.entry_type.in_(("host_earning", "payout")))
                                  .order_by(LedgerEntry.created_at.desc()).limit(min(limit, 1000)))).scalars().all()
    return [{"id": r.id, "booking_id": r.booking_id, "type": r.entry_type, "amount": r.amount, "currency": r.currency,
             "eligible_on": r.eligible_on, "created_at": r.created_at} for r in rows]


@router.get("/host/payouts", response_model=list[PayoutOut], tags=["host finance"])
async def host_payouts(session: Session, p: Principal = Depends(finance_reader)):
    return (await session.execute(select(Payout).where(Payout.tenant_id == p.tenant_id).order_by(Payout.created_at.desc()))).scalars().all()


@router.post("/host/payouts", response_model=list[PayoutOut], status_code=201, tags=["host finance"])
async def request_payout(session: Session, p: Principal = Depends(finance_writer)):
    balances = await ledger.host_balances(session, p.tenant_id, utcnow().date())
    created = []
    for cur, b in balances.items():
        if b["available"] > 0:
            po = Payout(id=uuid.uuid4(), tenant_id=p.tenant_id, amount=b["available"], currency=cur, requested_by=p.user_id)
            session.add(po)
            session.add(LedgerEntry(tenant_id=p.tenant_id, entry_type="payout", amount=-b["available"], currency=cur,
                                    reference=f"payout:{po.id}"))
            emit(session, "payout.requested", {"payout_id": po.id, "tenant_id": p.tenant_id, "amount": po.amount, "currency": cur}, SOURCE)
            created.append(po)
    if not created:
        raise DomainError("No funds are available for payout yet. Earnings unlock on the guest's check-in date.")
    await session.commit()
    return created


# ---------- platform admin ----------

@router.get("/admin/finance/summary", tags=["admin"])
async def finance_summary(_: PlatformAdmin, session: Session):
    rows = (await session.execute(select(LedgerEntry.currency, LedgerEntry.entry_type, func.sum(LedgerEntry.amount))
                                  .group_by(LedgerEntry.currency, LedgerEntry.entry_type))).all()
    out: dict = {}
    for cur, kind, total in rows:
        out.setdefault(cur, {})[kind] = total
    return out


@router.put("/admin/tenants/{tenant_id}/commission", tags=["admin"])
async def set_commission(tenant_id: uuid.UUID, body: CommissionIn, _: PlatformAdmin, session: Session):
    cfg = await session.get(TenantFeeConfig, tenant_id)
    if cfg:
        cfg.commission_pct = body.commission_pct
    else:
        session.add(TenantFeeConfig(tenant_id=tenant_id, commission_pct=body.commission_pct))
    await session.commit()
    return {"tenant_id": tenant_id, "commission_pct": body.commission_pct}


@router.get("/admin/payouts", response_model=list[PayoutOut], tags=["admin"])
async def admin_payouts(_: PlatformAdmin, session: Session, status: str = "pending"):
    return (await session.execute(select(Payout).where(Payout.status == status).order_by(Payout.created_at))).scalars().all()


@router.post("/admin/payouts/{payout_id}/mark-paid", response_model=PayoutOut, tags=["admin"])
async def mark_paid(payout_id: uuid.UUID, _: PlatformAdmin, session: Session):
    po = await session.get(Payout, payout_id)
    if not po:
        raise NotFound("Payout not found")
    if po.status != "pending":
        raise Conflict("Payout already settled")
    po.status, po.paid_at = "paid", utcnow()
    emit(session, "payout.paid", {"payout_id": po.id, "tenant_id": po.tenant_id, "amount": po.amount, "currency": po.currency}, SOURCE)
    await session.commit()
    return po
