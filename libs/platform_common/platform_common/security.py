"""Password hashing, JWT issue/verify and FastAPI auth dependencies."""
import base64
import hashlib
import hmac
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, Header, Request

from .errors import Forbidden, Unauthorized

_SCRYPT = dict(n=2**14, r=8, p=1, dklen=32)


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT)
    return "scrypt$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(digest).decode()


def verify_password(password: str, stored: str) -> bool:
    try:
        _, salt_b64, digest_b64 = stored.split("$")
    except ValueError:
        return False
    digest = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt_b64), **_SCRYPT)
    return hmac.compare_digest(digest, base64.b64decode(digest_b64))


# Tenant roles, most to least privileged.
TENANT_ROLES = ("owner", "admin", "manager", "front_desk", "housekeeping", "finance")
HOST_MANAGE_ROLES = {"owner", "admin", "manager"}


@dataclass
class Principal:
    user_id: uuid.UUID
    email: str
    name: str = ""
    platform_role: str = "user"  # "user" or "platform_admin"
    tenant_id: uuid.UUID | None = None
    tenant_role: str | None = None
    extra: dict = field(default_factory=dict)

    @property
    def is_platform_admin(self) -> bool:
        return self.platform_role == "platform_admin"


def create_access_token(principal: Principal, secret: str, issuer: str, ttl_minutes: int) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(principal.user_id),
        "email": principal.email,
        "name": principal.name,
        "prole": principal.platform_role,
        "iss": issuer,
        "iat": now,
        "exp": now + timedelta(minutes=ttl_minutes),
    }
    if principal.tenant_id:
        claims["tid"] = str(principal.tenant_id)
        claims["trole"] = principal.tenant_role
    return jwt.encode(claims, secret, algorithm="HS256")


def decode_access_token(token: str, secret: str, issuer: str) -> Principal:
    try:
        c = jwt.decode(token, secret, algorithms=["HS256"], issuer=issuer)
    except jwt.PyJWTError as exc:
        raise Unauthorized(f"Invalid token: {exc}") from exc
    return Principal(
        user_id=uuid.UUID(c["sub"]),
        email=c.get("email", ""),
        name=c.get("name", ""),
        platform_role=c.get("prole", "user"),
        tenant_id=uuid.UUID(c["tid"]) if c.get("tid") else None,
        tenant_role=c.get("trole"),
    )


def _settings(request: Request):
    return request.app.state.settings


async def optional_principal(request: Request, authorization: Annotated[str | None, Header()] = None) -> Principal | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    s = _settings(request)
    return decode_access_token(authorization.split(" ", 1)[1], s.jwt_secret, s.jwt_issuer)


async def current_principal(principal: Annotated[Principal | None, Depends(optional_principal)]) -> Principal:
    if principal is None:
        raise Unauthorized("Sign in required")
    return principal


def require_tenant_role(*roles: str):
    """Dependency: the token must be scoped to a tenant and hold one of `roles` (any role if none given)."""

    async def dep(p: Annotated[Principal, Depends(current_principal)]) -> Principal:
        if p.tenant_id is None:
            raise Forbidden("Switch to a business workspace first")
        if roles and p.tenant_role not in roles:
            raise Forbidden(f"Requires one of: {', '.join(roles)}")
        return p

    return dep


async def require_platform_admin(p: Annotated[Principal, Depends(current_principal)]) -> Principal:
    if not p.is_platform_admin:
        raise Forbidden("Platform administrators only")
    return p


async def require_internal(request: Request, x_internal_token: Annotated[str | None, Header()] = None) -> None:
    if not x_internal_token or not hmac.compare_digest(x_internal_token, _settings(request).internal_token):
        raise Forbidden("Internal endpoint")


CurrentPrincipal = Annotated[Principal, Depends(current_principal)]
OptionalPrincipal = Annotated[Principal | None, Depends(optional_principal)]
PlatformAdmin = Annotated[Principal, Depends(require_platform_admin)]
