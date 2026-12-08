import uuid
from datetime import date, datetime

from platform_common.db import Base, TenantScoped, Timestamps, UUIDPk, utcnow
from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

ACTIVE_STATUSES = ("held", "confirmed", "checked_in")


class BookableListing(Base):
    """Catalog facts (from listing.* events) plus host-owned pricing rules (owned here)."""

    __tablename__ = "bookable_listings"
    listing_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    title: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20))
    max_guests: Mapped[int] = mapped_column(Integer)
    base_price: Mapped[int] = mapped_column(Integer)
    cleaning_fee: Mapped[int] = mapped_column(Integer, default=0)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    cancellation_policy: Mapped[str] = mapped_column(String(20), default="moderate")
    city: Mapped[str] = mapped_column(String(120), default="")
    country: Mapped[str] = mapped_column(String(80), default="")
    photo_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    check_in_time: Mapped[str] = mapped_column(String(5), default="15:00")
    check_out_time: Mapped[str] = mapped_column(String(5), default="11:00")
    # host pricing rules
    weekend_price: Mapped[int | None] = mapped_column(Integer, nullable=True)
    min_nights: Mapped[int] = mapped_column(Integer, default=1)
    max_nights: Mapped[int] = mapped_column(Integer, default=30)
    weekly_discount_pct: Mapped[int] = mapped_column(Integer, default=0)
    monthly_discount_pct: Mapped[int] = mapped_column(Integer, default=0)


class SeasonalRate(UUIDPk, TenantScoped, Timestamps, Base):
    __tablename__ = "seasonal_rates"
    listing_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("bookable_listings.listing_id"), index=True)
    label: Mapped[str] = mapped_column(String(80), default="")
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)  # exclusive
    nightly_price: Mapped[int] = mapped_column(Integer)


class CalendarBlock(UUIDPk, TenantScoped, Timestamps, Base):
    __tablename__ = "calendar_blocks"
    listing_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("bookable_listings.listing_id"), index=True)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)  # exclusive
    reason: Mapped[str] = mapped_column(String(30), default="owner_use")
    note: Mapped[str] = mapped_column(String(300), default="")


class InventoryNight(Base):
    """One row per occupied night. The primary key is what makes double booking impossible."""

    __tablename__ = "inventory_nights"
    listing_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    night: Mapped[date] = mapped_column(Date, primary_key=True)
    booking_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    block_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)


class Booking(UUIDPk, TenantScoped, Timestamps, Base):
    __tablename__ = "bookings"
    code: Mapped[str] = mapped_column(String(12), unique=True, index=True)
    listing_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    listing_title: Mapped[str] = mapped_column(String(200))
    guest_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    guest_email: Mapped[str] = mapped_column(String(320))
    guest_name: Mapped[str] = mapped_column(String(200), default="")
    check_in: Mapped[date] = mapped_column(Date, index=True)
    check_out: Mapped[date] = mapped_column(Date)
    guests: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), index=True)
    currency: Mapped[str] = mapped_column(String(3))
    nightly: Mapped[list] = mapped_column(JSON)
    subtotal: Mapped[int] = mapped_column(Integer)
    discount: Mapped[int] = mapped_column(Integer, default=0)
    cleaning_fee: Mapped[int] = mapped_column(Integer, default=0)
    service_fee: Mapped[int] = mapped_column(Integer, default=0)
    taxes: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer)
    cancellation_policy: Mapped[str] = mapped_column(String(20))
    special_requests: Mapped[str] = mapped_column(Text, default="")
    hold_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_by: Mapped[str | None] = mapped_column(String(10), nullable=True)  # guest | host | system
    cancel_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    refund_amount: Mapped[int] = mapped_column(Integer, default=0)
    payment_intent_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)


class BookingEvent(UUIDPk, Base):
    """Audit trail of status, date and price changes."""

    __tablename__ = "booking_events"
    booking_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("bookings.id"), index=True)
    from_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    to_status: Mapped[str] = mapped_column(String(20))
    actor_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    note: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
