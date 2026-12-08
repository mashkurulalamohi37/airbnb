from fastapi import FastAPI
from platform_common.app_factory import create_service_app

from . import consumers
from .mailer import flush_emails
from .routes import router
from .settings import Settings


async def setup(app: FastAPI) -> None:
    consumers._settings = app.state.settings


def create_app(settings: Settings | None = None, **kw) -> FastAPI:
    settings = settings or Settings()
    consumers._settings = settings
    return create_service_app(settings, title="Messaging & Notifications", routers=[router], consumers=consumers.CONSUMERS,
                              periodic=[(settings.email_flush_seconds, flush_emails)], on_startup=setup, **kw)


app = create_app()
