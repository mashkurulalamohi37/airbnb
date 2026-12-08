import uuid
from datetime import date, datetime

from platform_common.db import Base, TenantScoped, Timestamps, UUIDPk, utcnow
from sqlalchemy import Date, DateTime, Float, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column


class PaymentIntent(UUIDPk, TenantScoped, Timestamps, Base):
    __tablename__ = "payment_intents"
    booking_id: Mapped[uuid.UUID] = mapped_column(Uuid, unique=True, index=True)
    booking_code: Mapped[str] = mapped_column(String(12))
    guest_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    guest_email: Mapped[str] = mapped_column(String(320))
    check_in: Mapped[date] = mapped_column(Date)
    amount: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3))
    service_fee: Mapped[int] = mapped_column(Integer, default=0)
    taxes: Mapped[int] = mapped_column(Integer, default=0)
    commission_pct: Mapped[float] = mapped_column(Float)
    commission_amount: Mapped[int] = mapped_column(Integer, default=0)
    host_amount: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="requires_payment", index=True)
    provider: Mapped[str] = mapped_column(String(30))
    provider_ref: Mapped[str | None] = mapped_column(String(120), nullable=True, unique=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(120), nullable=True, unique=True)
    card_last4: Mapped[str | None] = mapped_column(String(4), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(String(300), nullable=True)
    amount_refunded: Mapped[int] = mapped_column(Integer, default=0)
    attempts: Mapped[int] = mapped_column(Integer, default=0)


# Ledger entry types. Amounts are signed from the point of view of each bucket.
ENTRY_TYPES = ("guest_charge", "guest_refund", "service_fee", "tax", "commission", "host_earning", "payout")


class LedgerEntry(UUIDPk, TenantScoped, Base):
    """Append-only. Never update or delete rows; post a reversing entry instead."""

    __tablename__ = "ledger_entries"
    payment_intent_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    booking_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    entry_type: Mapped[str] = mapped_column(String(30), index=True)
    amount: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3))
    reference: Mapped[str] = mapped_column(String(160), unique=True)  # makes posting idempotent
    eligible_on: Mapped[date | None] = mapped_column(Date, nullable=True)  # host earnings unlock at check-in
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Payout(UUIDPk, TenantScoped, Timestamps, Base):
    __tablename__ = "payouts"
    amount: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3))
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | paid
    requested_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class TenantFeeConfig(Base):
    __tablename__ = "tenant_fee_configs"
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    commission_pct: Mapped[float] = mapped_column(Float)
