"""Helpers for service tests: run the app's lifespan and talk to it over ASGI, no network."""
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI


@asynccontextmanager
async def running(app: FastAPI):
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            yield client


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def asgi_client(app: FastAPI, internal_token: str) -> httpx.AsyncClient:
    """A client that calls another in-process app, as service-to-service HTTP would."""
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://internal",
                             headers={"x-internal-token": internal_token})


def database_url_for_tests(name: str) -> str:
    """SQLite in memory by default. Set TEST_POSTGRES_URL (e.g. postgresql+asyncpg://postgres@localhost:5433)
    to run against PostgreSQL; the database `<name>_test` must exist."""
    import os

    base = os.environ.get("TEST_POSTGRES_URL")
    return f"{base.rstrip('/')}/{name}_test" if base else "sqlite+aiosqlite:///:memory:"


async def reset_database(url: str) -> None:
    if url.startswith("sqlite"):
        return
    import platform_common.events  # noqa: F401  (registers outbox tables)

    from .db import Database

    db = Database(url)
    await db.drop_all()
    await db.dispose()
