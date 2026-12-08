from fastapi import FastAPI
from platform_common.app_factory import create_service_app
from platform_common.security import hash_password
from sqlalchemy import select

from .models import DEFAULT_PLANS, Plan, User
from .routes import router
from .settings import Settings


async def seed(app: FastAPI) -> None:
    s = app.state.settings
    async with app.state.db.sessionmaker() as session:
        for p in DEFAULT_PLANS:
            if not await session.get(Plan, p["code"]):
                session.add(Plan(**p))
        exists = (await session.execute(select(User).where(User.email == s.admin_email))).scalar_one_or_none()
        if not exists:
            session.add(User(email=s.admin_email, password_hash=hash_password(s.admin_password),
                             full_name="Platform Admin", platform_role="platform_admin"))
        await session.commit()


def create_app(settings: Settings | None = None, **kw) -> FastAPI:
    return create_service_app(settings or Settings(), title="Identity & Tenancy", routers=[router], on_startup=seed, **kw)


app = create_app()
