"""Transactional outbox, idempotent inbox and the event bus (RabbitMQ or in-memory).

Write side: a service calls `emit(session, type, data)` inside the same transaction as its
state change. A relay publishes unpublished outbox rows to the bus afterwards, so an event
is never lost and never published for a rolled-back change.

Read side: `Consumer` handlers run inside a transaction that also records the event id in
`processed_events`, so redelivered events are applied once.
"""
import asyncio
import json
import logging
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, String, Uuid, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base, Database, utcnow

log = logging.getLogger("platform.events")


class OutboxEvent(Base):
    __tablename__ = "outbox_events"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    event_type: Mapped[str] = mapped_column(String(120), index=True)
    payload: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)


class ProcessedEvent(Base):
    __tablename__ = "processed_events"
    event_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    consumer: Mapped[str] = mapped_column(String(120), primary_key=True)
    processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


def _jsonable(data: Any) -> Any:
    return json.loads(json.dumps(data, default=str))


def emit(session: AsyncSession, event_type: str, data: dict, source: str = "") -> OutboxEvent:
    ev_id = uuid.uuid4()
    envelope = {
        "id": str(ev_id),
        "type": event_type,
        "source": source,
        "occurred_at": utcnow().isoformat(),
        "data": _jsonable(data),
    }
    row = OutboxEvent(id=ev_id, event_type=event_type, payload=envelope)
    session.add(row)
    return row


Handler = Callable[[AsyncSession, dict], Awaitable[None]]


@dataclass
class Consumer:
    name: str  # durable queue name suffix, unique per service
    bindings: list[str]  # routing keys, e.g. ["booking.confirmed", "payment.*"]
    handler: Handler


def _matches(pattern: str, key: str) -> bool:
    p, k = pattern.split("."), key.split(".")
    if p == ["#"]:
        return True
    if len(p) != len(k):
        return False
    return all(a == "*" or a == b for a, b in zip(p, k))


class EventBus:
    async def connect(self) -> None: ...
    async def close(self) -> None: ...
    async def publish(self, envelope: dict) -> None: raise NotImplementedError
    async def subscribe(self, queue: str, bindings: list[str], callback: Callable[[dict], Awaitable[None]]) -> None:
        raise NotImplementedError


class InMemoryBus(EventBus):
    """Synchronous fan-out inside one process. Used in tests and for the all-in-one dev mode."""

    def __init__(self):
        self.subscribers: list[tuple[str, list[str], Callable[[dict], Awaitable[None]]]] = []
        self.published: list[dict] = []

    async def publish(self, envelope: dict) -> None:
        self.published.append(envelope)
        for _, bindings, cb in list(self.subscribers):
            if any(_matches(b, envelope["type"]) for b in bindings):
                await cb(envelope)

    async def subscribe(self, queue, bindings, callback) -> None:
        self.subscribers.append((queue, bindings, callback))


class RabbitBus(EventBus):
    def __init__(self, url: str, exchange: str):
        self.url, self.exchange_name = url, exchange
        self.connection = self.channel = self.exchange = None

    async def connect(self) -> None:
        import aio_pika

        for attempt in range(30):
            try:
                self.connection = await aio_pika.connect_robust(self.url)
                break
            except Exception as exc:  # broker still starting
                log.warning("RabbitMQ not ready (%s), retry %s", exc, attempt)
                await asyncio.sleep(2)
        else:
            raise RuntimeError("RabbitMQ unreachable")
        self.channel = await self.connection.channel()
        await self.channel.set_qos(prefetch_count=20)
        self.exchange = await self.channel.declare_exchange(self.exchange_name, aio_pika.ExchangeType.TOPIC, durable=True)
        dlx = await self.channel.declare_exchange(self.exchange_name + ".dlx", aio_pika.ExchangeType.FANOUT, durable=True)
        dead = await self.channel.declare_queue("dead_letters", durable=True)
        await dead.bind(dlx)

    async def close(self) -> None:
        if self.connection:
            await self.connection.close()

    async def publish(self, envelope: dict) -> None:
        import aio_pika

        msg = aio_pika.Message(
            body=json.dumps(envelope).encode(),
            content_type="application/json",
            message_id=envelope["id"],
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )
        await self.exchange.publish(msg, routing_key=envelope["type"])

    async def subscribe(self, queue, bindings, callback) -> None:
        # One channel per queue with prefetch 1: events of a queue are applied in order, one at a time.
        channel = await self.connection.channel()
        await channel.set_qos(prefetch_count=1)
        exchange = await channel.get_exchange(self.exchange_name)
        q = await channel.declare_queue(
            queue, durable=True, arguments={"x-dead-letter-exchange": self.exchange_name + ".dlx"}
        )
        for key in bindings:
            await q.bind(exchange, routing_key=key)

        async def on_message(message):
            try:
                await callback(json.loads(message.body))
            except Exception:
                log.exception("Handler failed for %s on %s; dead-lettering", message.message_id, queue)
                await message.reject(requeue=False)
            else:
                await message.ack()

        await q.consume(on_message)


def make_bus(settings) -> EventBus:
    if settings.event_bus == "rabbitmq":
        return RabbitBus(settings.rabbitmq_url, settings.events_exchange)
    return InMemoryBus()


async def relay_once(db: Database, bus: EventBus, batch: int = 100) -> int:
    """Publish pending outbox rows. Returns how many were published."""
    async with db.sessionmaker() as s:
        rows = (
            await s.execute(
                select(OutboxEvent)
                .where(OutboxEvent.published_at.is_(None))
                .order_by(OutboxEvent.created_at)
                .limit(batch)
                .with_for_update(skip_locked=True)
            )
        ).scalars().all()
        for row in rows:
            await bus.publish(row.payload)
            row.published_at = utcnow()
        await s.commit()
        return len(rows)


async def relay_forever(db: Database, bus: EventBus, interval: float) -> None:
    while True:
        try:
            while await relay_once(db, bus):
                pass
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Outbox relay failed")
        await asyncio.sleep(interval)


def make_callback(db: Database, service: str, consumer: Consumer) -> Callable[[dict], Awaitable[None]]:
    consumer_key = f"{service}.{consumer.name}"

    async def callback(envelope: dict) -> None:
        ev_id = uuid.UUID(envelope["id"])
        for attempt in range(3):
            async with db.sessionmaker() as s:
                if await s.get(ProcessedEvent, (ev_id, consumer_key)):
                    return  # already applied
                await consumer.handler(s, envelope)
                s.add(ProcessedEvent(event_id=ev_id, consumer=consumer_key))
                try:
                    await s.commit()
                    return
                except IntegrityError:
                    # Either a duplicate delivery committed first (the retry sees it and returns)
                    # or the handler raced another writer; run it again on fresh state.
                    await s.rollback()
        raise RuntimeError(f"{consumer_key} could not apply event {ev_id}")

    return callback
