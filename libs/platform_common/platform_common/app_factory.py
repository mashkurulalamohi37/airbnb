import asyncio
import logging
import uuid
from collections.abc import Awaitable, Callable, Sequence
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from .config import ServiceSettings
from .db import Database
from .errors import install_error_handlers
from .events import Consumer, EventBus, make_bus, make_callback, relay_forever

log = logging.getLogger("platform")

PeriodicTask = tuple[float, Callable[[FastAPI], Awaitable[None]]]


def create_service_app(
    settings: ServiceSettings,
    *,
    title: str,
    routers: Sequence[APIRouter],
    consumers: Sequence[Consumer] = (),
    periodic: Sequence[PeriodicTask] = (),
    http_clients: dict[str, str] | None = None,
    bus: EventBus | None = None,
    run_background: bool = True,
    on_startup: Callable[[FastAPI], Awaitable[None]] | None = None,
) -> FastAPI:
    """Build a FastAPI app with DB, event bus, outbox relay, consumers, health checks and error handling.

    run_background=False skips the relay loop and periodic jobs; tests drive them by hand.
    http_clients maps a name to a base URL for service-to-service calls (app.state.clients[name]).
    """

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db = Database(settings.database_url)
        app.state.db = db
        app.state.bus = bus or make_bus(settings)
        app.state.clients = getattr(app.state, "clients", None) or {}
        for name, base_url in (http_clients or {}).items():
            app.state.clients.setdefault(
                name, httpx.AsyncClient(base_url=base_url, timeout=10, headers={"x-internal-token": settings.internal_token})
            )
        if settings.create_tables_on_startup:
            await db.create_all()
        await app.state.bus.connect()
        for c in consumers:
            await app.state.bus.subscribe(f"{settings.service_name}.{c.name}", c.bindings, make_callback(db, settings.service_name, c))
        if on_startup:
            await on_startup(app)
        tasks: list[asyncio.Task] = []
        if run_background:
            tasks.append(asyncio.create_task(relay_forever(db, app.state.bus, settings.outbox_poll_seconds)))
            for interval, fn in periodic:
                tasks.append(asyncio.create_task(_every(interval, fn, app)))
        try:
            yield
        finally:
            for t in tasks:
                t.cancel()
            for client in app.state.clients.values():
                await client.aclose()
            await app.state.bus.close()
            await db.dispose()

    app = FastAPI(title=title, lifespan=lifespan)
    app.state.settings = settings
    install_error_handlers(app)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_id(request: Request, call_next):
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex
        response = await call_next(request)
        response.headers["x-request-id"] = rid
        return response

    @app.get("/healthz", tags=["ops"])
    async def healthz():
        return {"status": "ok", "service": settings.service_name}

    @app.get("/readyz", tags=["ops"])
    async def readyz(request: Request):
        async with request.app.state.db.sessionmaker() as s:
            await s.execute(text("select 1"))
        return {"status": "ready", "service": settings.service_name}

    for r in routers:
        app.include_router(r)
    return app


async def _every(interval: float, fn, app) -> None:
    while True:
        try:
            await fn(app)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Periodic task %s failed", getattr(fn, "__name__", fn))
        await asyncio.sleep(interval)


async def get_session(request: Request):
    async with request.app.state.db.sessionmaker() as s:
        yield s


Session = Annotated[AsyncSession, Depends(get_session)]


def client(request: Request, name: str) -> httpx.AsyncClient:
    return request.app.state.clients[name]
