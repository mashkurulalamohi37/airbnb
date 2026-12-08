import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StayIn(BaseModel):
    listing_id: uuid.UUID
    check_in: date
    check_out: date
    guests: int = Field(ge=1, le=50)

    @model_validator(mode="after")
    def _dates(self):
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be after check_in")
        return self


class BookingIn(StayIn):
    special_requests: str = Field(default="", max_length=2000)


class QuoteOut(BaseModel):
    listing_id: uuid.UUID
    check_in: date
    check_out: date
    guests: int
    available: bool
    nights: int
    nightly: list[dict]
    subtotal: int
    discount: int
    cleaning_fee: int
    service_fee: int
    taxes: int
    total: int
    currency: str
    notes: list[str]
    cancellation_policy: str


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    code: str
    tenant_id: uuid.UUID
    listing_id: uuid.UUID
    listing_title: str
    guest_id: uuid.UUID
    guest_email: str
    guest_name: str
    check_in: date
    check_out: date
    guests: int
    status: str
    currency: str
    nightly: list[dict]
    subtotal: int
    discount: int
    cleaning_fee: int
    service_fee: int
    taxes: int
    total: int
    cancellation_policy: str
    special_requests: str
    hold_expires_at: datetime | None
    confirmed_at: datetime | None
    cancelled_at: datetime | None
    cancelled_by: str | None
    cancel_reason: str | None
    refund_amount: int
    payment_intent_id: uuid.UUID | None
    created_at: datetime


class CancelIn(BaseModel):
    reason: str = Field(default="", max_length=500)


class CancelPreview(BaseModel):
    refund_amount: int
    explanation: str


class PricingIn(BaseModel):
    weekend_price: int | None = Field(default=None, ge=0)
    min_nights: int = Field(default=1, ge=1, le=365)
    max_nights: int = Field(default=30, ge=1, le=365)
    weekly_discount_pct: int = Field(default=0, ge=0, le=90)
    monthly_discount_pct: int = Field(default=0, ge=0, le=90)


class PricingOut(PricingIn):
    model_config = ConfigDict(from_attributes=True)
    listing_id: uuid.UUID
    base_price: int
    cleaning_fee: int
    currency: str


class RangeIn(BaseModel):
    start_date: date
    end_date: date  # exclusive

    @model_validator(mode="after")
    def _range(self):
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        if (self.end_date - self.start_date).days > 366:
            raise ValueError("Ranges are limited to one year")
        return self


class SeasonalRateIn(RangeIn):
    label: str = Field(default="", max_length=80)
    nightly_price: int = Field(gt=0)


class SeasonalRateOut(SeasonalRateIn):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    listing_id: uuid.UUID


class BlockIn(RangeIn):
    reason: str = Field(default="owner_use", pattern="^(owner_use|maintenance|other)$")
    note: str = Field(default="", max_length=300)


class BlockOut(BlockIn):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    listing_id: uuid.UUID


class CalendarDay(BaseModel):
    date: date
    price: int
    status: str  # available | booked | held | blocked
    booking_code: str | None = None
    block_id: uuid.UUID | None = None


class AvailabilityIn(BaseModel):
    listing_ids: list[uuid.UUID] = Field(max_length=1000)
    check_in: date
    check_out: date
