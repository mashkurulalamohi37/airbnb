import uuid
from datetime import datetime

from platform_common.db import Base, Timestamps, UUIDPk, utcnow
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column


class Notification(UUIDPk, Timestamps, Base):
    """In-app notification for one user, or for a whole tenant workspace when user_id is empty."""

    __tablename__ = "notifications"
    user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    tenant_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(60))
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text, default="")
    link: Mapped[str | None] = mapped_column(String(500), nullable=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class EmailMessage(UUIDPk, Timestamps, Base):
    __tablename__ = "email_messages"
    to: Mapped[str] = mapped_column(String(320), index=True)
    subject: Mapped[str] = mapped_column(String(300))
    body: Mapped[str] = mapped_column(Text)
    template: Mapped[str] = mapped_column(String(60))
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)  # queued | sent | failed
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(String(500), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Conversation(UUIDPk, Timestamps, Base):
    __tablename__ = "conversations"
    booking_id: Mapped[uuid.UUID] = mapped_column(Uuid, unique=True)
    booking_code: Mapped[str] = mapped_column(String(12))
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    guest_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    guest_name: Mapped[str] = mapped_column(String(200), default="")
    listing_title: Mapped[str] = mapped_column(String(200))
    last_message_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Message(UUIDPk, Base):
    __tablename__ = "messages"
    conversation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("conversations.id"), index=True)
    sender_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    sender_role: Mapped[str] = mapped_column(String(10))  # guest | host | system
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
