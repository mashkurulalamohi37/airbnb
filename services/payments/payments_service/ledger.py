"""Double-entry-style postings for charges, refunds and payouts.

Each charge is split into buckets: tax, platform service fee, platform commission and host
earning. They always add up to the guest charge. Refunds post negative entries to the same
buckets, so every balance is a plain SUM over the ledger.
"""
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import LedgerEntry, PaymentIntent


def split_charge(amount: int, service_fee: int, taxes: int, commission_pct: float) -> tuple[int, int]:
    stay_value = amount - service_fee - taxes
    commission = round(stay_value * commission_pct / 100)
    return commission, stay_value - commission


def _entry(intent: PaymentIntent, kind: str, amount: int, ref: str, eligible_on: date | None = None) -> LedgerEntry:
    return LedgerEntry(tenant_id=intent.tenant_id, payment_intent_id=intent.id, booking_id=intent.booking_id,
                       entry_type=kind, amount=amount, currency=intent.currency, reference=ref, eligible_on=eligible_on)


def post_charge(session: AsyncSession, intent: PaymentIntent) -> None:
    ref = f"{intent.id}:charge"
    session.add_all([
        _entry(intent, "guest_charge", intent.amount, f"{ref}:guest"),
        _entry(intent, "tax", intent.taxes, f"{ref}:tax"),
        _entry(intent, "service_fee", intent.service_fee, f"{ref}:fee"),
        _entry(intent, "commission", intent.commission_amount, f"{ref}:commission"),
        _entry(intent, "host_earning", intent.host_amount, f"{ref}:host", intent.check_in),
    ])


def refund_split(intent: PaymentIntent, refund: int) -> dict[str, int]:
    if refund >= intent.amount - intent.amount_refunded and intent.amount_refunded == 0:
        return {"tax": intent.taxes, "service_fee": intent.service_fee, "commission": intent.commission_amount,
                "host_earning": intent.host_amount}
    base = intent.amount - intent.service_fee  # partial refunds keep the service fee
    ratio = refund / base if base else 0
    tax = round(intent.taxes * ratio)
    commission = round(intent.commission_amount * ratio)
    return {"tax": tax, "service_fee": 0, "commission": commission, "host_earning": refund - tax - commission}


def post_refund(session: AsyncSession, intent: PaymentIntent, refund: int, key: str) -> None:
    ref = f"{intent.id}:refund:{key}"
    session.add(_entry(intent, "guest_refund", -refund, f"{ref}:guest"))
    for kind, amt in refund_split(intent, refund).items():
        if amt:
            session.add(_entry(intent, kind, -amt, f"{ref}:{kind}", intent.check_in if kind == "host_earning" else None))


async def host_balances(session: AsyncSession, tenant_id, today: date) -> dict[str, dict[str, int]]:
    rows = (await session.execute(
        select(LedgerEntry.currency, LedgerEntry.entry_type, LedgerEntry.eligible_on, func.sum(LedgerEntry.amount))
        .where(LedgerEntry.tenant_id == tenant_id, LedgerEntry.entry_type.in_(("host_earning", "payout")))
        .group_by(LedgerEntry.currency, LedgerEntry.entry_type, LedgerEntry.eligible_on))).all()
    out: dict[str, dict[str, int]] = {}
    for cur, kind, eligible_on, total in rows:
        eligible = eligible_on is not None and eligible_on <= today
        b = out.setdefault(cur, {"available": 0, "pending": 0, "paid_out": 0})
        if kind == "payout":
            b["available"] += total
            b["paid_out"] -= total
        elif eligible:
            b["available"] += total
        else:
            b["pending"] += total
    return out
