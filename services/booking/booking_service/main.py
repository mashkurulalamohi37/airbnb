from fastapi import FastAPI
from platform_common.app_factory import create_service_app

from . import service as svc
from .consumers import CONSUMERS
from .routes import router
from .settings import Settings


async def sweep_expired_holds(app: FastAPI) -> None:
    async with app.state.db.sessionmaker() as session:
        await svc.expire_holds(session)


def create_app(settings: Settings | None = None, **kw) -> FastAPI:
    settings = settings or Settings()
    return create_service_app(settings, title="Booking, Pricing & Inventory", routers=[router], consumers=CONSUMERS,
                              periodic=[(settings.expiry_sweep_seconds, sweep_expired_holds)], **kw)


app = create_app()
