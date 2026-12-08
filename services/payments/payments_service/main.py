from fastapi import FastAPI
from platform_common.app_factory import create_service_app

from . import consumers
from .providers import make_provider
from .routes import router
from .settings import Settings


async def setup(app: FastAPI) -> None:
    consumers._app = app


def create_app(settings: Settings | None = None, **kw) -> FastAPI:
    settings = settings or Settings()
    kw.setdefault("http_clients", {"booking": settings.booking_url})
    app = create_service_app(settings, title="Payments & Ledger", routers=[router], consumers=consumers.CONSUMERS,
                             on_startup=setup, **kw)
    app.state.provider = make_provider(settings.payment_provider)
    return app


app = create_app()
