import uuid
from datetime import datetime

from platform_common.db import Base, Timestamps, UUIDPk
from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship


class User(UUIDPk, Timestamps, Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(200), default="")
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    platform_role: Mapped[str] = mapped_column(String(30), default="user")
    status: Mapped[str] = mapped_column(String(20), default="active")
    memberships: Mapped[list["Membership"]] = relationship(back_populates="user", lazy="selectin")


class Plan(Base):
    __tablename__ = "plans"
    code: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    monthly_price: Mapped[int] = mapped_column(Integer)  # minor units (cents)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    max_listings: Mapped[int] = mapped_column(Integer)
    max_staff: Mapped[int] = mapped_column(Integer)
    trial_days: Mapped[int] = mapped_column(Integer, default=14)
    features: Mapped[list] = mapped_column(JSON, default=list)


class Tenant(UUIDPk, Timestamps, Base):
    __tablename__ = "tenants"
    name: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(63), unique=True, index=True)
    business_type: Mapped[str] = mapped_column(String(40), default="host")
    status: Mapped[str] = mapped_column(String(20), default="active")  # active | suspended
    plan_code: Mapped[str] = mapped_column(ForeignKey("plans.code"), default="starter")
    trial_ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    branding: Mapped[dict] = mapped_column(JSON, default=dict)  # logo_url, primary_color, accent_color, tagline
    custom_domain: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True)
    settings: Mapped[dict] = mapped_column(JSON, default=dict)
    memberships: Mapped[list["Membership"]] = relationship(back_populates="tenant", lazy="selectin")


class Membership(UUIDPk, Timestamps, Base):
    __tablename__ = "memberships"
    __table_args__ = (UniqueConstraint("user_id", "tenant_id"),)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tenants.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(30))
    user: Mapped[User] = relationship(back_populates="memberships", lazy="selectin")
    tenant: Mapped[Tenant] = relationship(back_populates="memberships", lazy="selectin")


class AuditLog(UUIDPk, Timestamps, Base):
    __tablename__ = "audit_logs"
    actor_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    tenant_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(80))
    details: Mapped[dict] = mapped_column(JSON, default=dict)


DEFAULT_PLANS = [
    dict(code="starter", name="Starter", monthly_price=2900, max_listings=3, max_staff=2, trial_days=14,
         features=["marketplace_listing", "calendar", "messaging"]),
    dict(code="growth", name="Growth", monthly_price=9900, max_listings=25, max_staff=15, trial_days=14,
         features=["marketplace_listing", "calendar", "messaging", "branded_site", "reports"]),
    dict(code="enterprise", name="Enterprise", monthly_price=29900, max_listings=500, max_staff=200, trial_days=30,
         features=["marketplace_listing", "calendar", "messaging", "branded_site", "reports", "custom_domain", "api_access"]),
]
