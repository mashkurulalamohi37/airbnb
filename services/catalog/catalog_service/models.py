import uuid
from datetime import datetime

from platform_common.db import Base, TenantScoped, Timestamps, UUIDPk
from sqlalchemy import JSON, DateTime, Float, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

PROPERTY_TYPES = ["apartment", "house", "villa", "cabin", "cottage", "hotel_room", "resort_room", "guesthouse", "unique_stay"]
AMENITIES = [
    "wifi", "kitchen", "washer", "dryer", "air_conditioning", "heating", "workspace", "tv", "pool", "hot_tub",
    "free_parking", "ev_charger", "gym", "breakfast", "bbq_grill", "fireplace", "beach_access", "lake_access",
    "ski_in_out", "pets_allowed", "step_free_access", "wide_doorways", "accessible_bathroom", "crib", "smoke_alarm",
    "first_aid_kit", "self_check_in", "garden", "balcony", "sea_view",
    "essentials", "hot_water", "hair_dryer", "iron", "coffee_maker", "fridge", "microwave", "dishwasher", "bathtub",
    "carbon_monoxide_alarm", "fire_extinguisher", "safe", "luggage_dropoff", "long_stays", "outdoor_dining",
    "room_service", "airport_shuttle", "mountain_view", "city_view",
]
CANCELLATION_POLICIES = ["flexible", "moderate", "strict"]


class TenantProjection(Base):
    """Copy of tenant facts from identity events. Never written by this service's API."""

    __tablename__ = "tenant_profiles"
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    slug: Mapped[str] = mapped_column(String(63), index=True)
    name: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20))
    max_listings: Mapped[int] = mapped_column(Integer, default=3)
    branding: Mapped[dict] = mapped_column(JSON, default=dict)


class Listing(UUIDPk, TenantScoped, Timestamps, Base):
    __tablename__ = "listings"
    title: Mapped[str] = mapped_column(String(200))
    property_type: Mapped[str] = mapped_column(String(40), default="apartment")
    description: Mapped[str] = mapped_column(Text, default="")
    address_line: Mapped[str] = mapped_column(String(300), default="")
    city: Mapped[str] = mapped_column(String(120), default="", index=True)
    country: Mapped[str] = mapped_column(String(80), default="")
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_guests: Mapped[int] = mapped_column(Integer, default=2)
    bedrooms: Mapped[int] = mapped_column(Integer, default=1)
    beds: Mapped[int] = mapped_column(Integer, default=1)
    bathrooms: Mapped[float] = mapped_column(Float, default=1)
    amenities: Mapped[list] = mapped_column(JSON, default=list)
    house_rules: Mapped[str] = mapped_column(Text, default="")
    check_in_instructions: Mapped[str] = mapped_column(Text, default="")
    check_in_time: Mapped[str] = mapped_column(String(5), default="15:00")
    check_out_time: Mapped[str] = mapped_column(String(5), default="11:00")
    cancellation_policy: Mapped[str] = mapped_column(String(20), default="moderate")
    base_price: Mapped[int] = mapped_column(Integer, default=0)  # minor units per night
    cleaning_fee: Mapped[int] = mapped_column(Integer, default=0)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    photos: Mapped[list] = mapped_column(JSON, default=list)  # [{url, caption}]
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)  # draft|published|paused|archived
    rating_avg: Mapped[float] = mapped_column(Float, default=0)
    rating_count: Mapped[int] = mapped_column(Integer, default=0)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class WishlistItem(UUIDPk, Timestamps, Base):
    __tablename__ = "wishlist_items"
    __table_args__ = (UniqueConstraint("user_id", "listing_id"),)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    listing_id: Mapped[uuid.UUID] = mapped_column(Uuid)


class Review(UUIDPk, TenantScoped, Timestamps, Base):
    """A guest's review of a stay. booking_id is set for reviews written here; imported history has none."""

    __tablename__ = "reviews"
    listing_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    booking_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, unique=True, nullable=True)
    author_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    author_name: Mapped[str] = mapped_column(String(120))
    author_location: Mapped[str] = mapped_column(String(120), default="")
    rating: Mapped[int] = mapped_column(Integer)
    body: Mapped[str] = mapped_column(Text)
    stayed_on: Mapped[str] = mapped_column(String(7), default="")  # YYYY-MM, shown as "Stayed March 2026"
    source: Mapped[str] = mapped_column(String(20), default="guest")  # guest | imported
    # Optional 1-5 scores per aspect of the stay (see REVIEW_CATEGORIES).
    cleanliness: Mapped[int | None] = mapped_column(Integer, nullable=True)
    accuracy: Mapped[int | None] = mapped_column(Integer, nullable=True)
    checkin: Mapped[int | None] = mapped_column(Integer, nullable=True)
    communication: Mapped[int | None] = mapped_column(Integer, nullable=True)
    location: Mapped[int | None] = mapped_column(Integer, nullable=True)
    value: Mapped[int | None] = mapped_column(Integer, nullable=True)


REVIEW_CATEGORIES = ["cleanliness", "accuracy", "checkin", "communication", "location", "value"]
