import re
import uuid
from datetime import datetime

from platform_common.security import TENANT_ROLES
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{1,61}[a-z0-9])?$")


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=200)


class LoginIn(BaseModel):
    email: EmailStr
    password: str
    tenant_id: uuid.UUID | None = None


class SwitchTenantIn(BaseModel):
    tenant_id: uuid.UUID | None = None


class MembershipOut(BaseModel):
    tenant_id: uuid.UUID
    tenant_name: str
    tenant_slug: str
    role: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    email: str
    full_name: str
    phone: str | None
    platform_role: str


class MeOut(UserOut):
    memberships: list[MembershipOut]
    active_tenant_id: uuid.UUID | None = None
    active_role: str | None = None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    tenant_id: uuid.UUID | None = None
    tenant_role: str | None = None


class UpdateMeIn(BaseModel):
    full_name: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=40)


class Branding(BaseModel):
    logo_url: str | None = None
    primary_color: str = "#0F766E"
    accent_color: str = "#F59E0B"
    tagline: str | None = None

    @field_validator("primary_color", "accent_color")
    @classmethod
    def _hex(cls, v: str) -> str:
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", v):
            raise ValueError("Use a hex colour like #0F766E")
        return v


class TenantCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    slug: str
    business_type: str = Field(default="host", pattern="^(host|hotel|resort|agency|property_manager)$")
    plan_code: str = "starter"

    @field_validator("slug")
    @classmethod
    def _slug(cls, v: str) -> str:
        v = v.lower()
        if not SLUG_RE.match(v):
            raise ValueError("Slug: 3-63 lowercase letters, digits or hyphens")
        return v


class TenantUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    branding: Branding | None = None
    custom_domain: str | None = None
    settings: dict | None = None


class TenantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    slug: str
    business_type: str
    status: str
    plan_code: str
    trial_ends_at: datetime | None
    branding: dict
    custom_domain: str | None
    created_at: datetime


class PublicTenantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    slug: str
    business_type: str
    branding: dict


class TenantWithTokenOut(BaseModel):
    tenant: TenantOut
    access_token: str


class MemberIn(BaseModel):
    email: EmailStr
    role: str

    @field_validator("role")
    @classmethod
    def _role(cls, v: str) -> str:
        if v not in TENANT_ROLES or v == "owner":
            raise ValueError(f"Role must be one of {', '.join(r for r in TENANT_ROLES if r != 'owner')}")
        return v


class MemberOut(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str
    role: str


class PlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    code: str
    name: str
    monthly_price: int
    currency: str
    max_listings: int
    max_staff: int
    trial_days: int
    features: list[str]


class PlanChangeIn(BaseModel):
    plan_code: str


class TenantStatusIn(BaseModel):
    status: str = Field(pattern="^(active|suspended)$")
    reason: str | None = None
