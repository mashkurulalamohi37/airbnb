from fastapi import FastAPI
from platform_common.app_factory import create_service_app
from sqlalchemy import text

from .consumers import CONSUMERS
from .models import REVIEW_CATEGORIES
from .routes import router
from .settings import Settings


async def upgrade_schema(app: FastAPI) -> None:
    """Add columns introduced after a database was first created (create_all only makes missing tables).

    Stand-in until Alembic migrations land; each statement is idempotent on PostgreSQL.
    """
    if app.state.db.engine.dialect.name != "postgresql":
        return
    async with app.state.db.engine.begin() as conn:
        for col in REVIEW_CATEGORIES:
            await conn.execute(text(f"ALTER TABLE reviews ADD COLUMN IF NOT EXISTS {col} INTEGER"))


def create_app(settings: Settings | None = None, **kw) -> FastAPI:
    settings = settings or Settings()
    kw.setdefault("http_clients", {"booking": settings.booking_url})
    kw.setdefault("on_startup", upgrade_schema)
    return create_service_app(settings, title="Catalog & Search", routers=[router], consumers=CONSUMERS, **kw)


app = create_app()
