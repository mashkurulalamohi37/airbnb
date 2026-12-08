import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .models import AMENITIES, CANCELLATION_POLICIES, PROPERTY_TYPES


class Photo(BaseModel):
    url: str = Field(max_length=1000)
    caption: str = Field(default="", max_length=200)


class ListingBase(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    property_type: str | None = None
    description: str | None = Field(default=None, max_length=10000)
    address_line: str | None = Field(default=None, max_length=300)
    city: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, max_length=80)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    max_guests: int | None = Field(default=None, ge=1, le=50)
    bedrooms: int | None = Field(default=None, ge=0, le=50)
    beds: int | None = Field(default=None, ge=0, le=100)
    bathrooms: float | None = Field(default=None, ge=0, le=50)
    amenities: list[str] | None = None
    house_rules: str | None = Field(default=None, max_length=5000)
    check_in_instructions: str | None = Field(default=None, max_length=5000)
    check_in_time: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    check_out_time: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    cancellation_policy: str | None = None
    base_price: int | None = Field(default=None, ge=0)
    cleaning_fee: int | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, pattern="^[A-Z]{3}$")
    photos: list[Photo] | None = None

    @field_validator("property_type")
    @classmethod
    def _pt(cls, v):
        if v is not None and v not in PROPERTY_TYPES:
            raise ValueError(f"property_type must be one of {PROPERTY_TYPES}")
        return v

    @field_validator("amenities")
    @classmethod
    def _am(cls, v):
        if v is not None:
            bad = [a for a in v if a not in AMENITIES]
            if bad:
                raise ValueError(f"Unknown amenities: {bad}")
            return sorted(set(v))
        return v

    @field_validator("cancellation_policy")
    @classmethod
    def _cp(cls, v):
        if v is not None and v not in CANCELLATION_POLICIES:
            raise ValueError(f"cancellation_policy must be one of {CANCELLATION_POLICIES}")
        return v


class ListingCreate(ListingBase):
    title: str = Field(min_length=3, max_length=200)


class ListingUpdate(ListingBase):
    pass


class ListingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    tenant_id: uuid.UUID
    title: str
    property_type: str
    description: str
    address_line: str
    city: str
    country: str
    lat: float | None
    lng: float | None
    max_guests: int
    bedrooms: int
    beds: int
    bathrooms: float
    amenities: list[str]
    house_rules: str
    check_in_time: str
    check_out_time: str
    cancellation_policy: str
    base_price: int
    cleaning_fee: int
    currency: str
    photos: list[dict]
    status: str
    rating_avg: float
    rating_count: int
    published_at: datetime | None
    created_at: datetime


class HostListingOut(ListingOut):
    check_in_instructions: str


class PublicListingOut(ListingOut):
    host_name: str | None = None
    host_slug: str | None = None


class SearchPage(BaseModel):
    items: list[PublicListingOut]
    total: int
    page: int
    page_size: int


class ReviewScores(BaseModel):
    cleanliness: int | None = Field(default=None, ge=1, le=5)
    accuracy: int | None = Field(default=None, ge=1, le=5)
    checkin: int | None = Field(default=None, ge=1, le=5)
    communication: int | None = Field(default=None, ge=1, le=5)
    location: int | None = Field(default=None, ge=1, le=5)
    value: int | None = Field(default=None, ge=1, le=5)


class ReviewCreate(ReviewScores):
    booking_id: uuid.UUID
    rating: int = Field(ge=1, le=5)
    body: str = Field(min_length=10, max_length=2000)


class ReviewImport(ReviewScores):
    """Review history brought over from another channel when a host moves to the platform."""

    author_name: str = Field(min_length=1, max_length=120)
    author_location: str = Field(default="", max_length=120)
    rating: int = Field(ge=1, le=5)
    body: str = Field(min_length=10, max_length=2000)
    stayed_on: str = Field(default="", pattern=r"^(\d{4}-\d{2})?$")


class ReviewOut(ReviewScores):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    listing_id: uuid.UUID
    author_name: str
    author_location: str
    rating: int
    body: str
    stayed_on: str
    source: str
    created_at: datetime


class ReviewPage(BaseModel):
    items: list[ReviewOut]
    total: int
    rating_avg: float
    rating_count: int
    categories: dict[str, float] = {}  # average score per category, only categories that have scores
    distribution: dict[int, int] = {}  # number of reviews per star rating
