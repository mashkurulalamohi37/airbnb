import uuid
from datetime import datetime

from fastapi import APIRouter, Query
from platform_common.app_factory import Session
from platform_common.db import utcnow
from platform_common.errors import NotFound
from platform_common.security import CurrentPrincipal, PlatformAdmin, Principal
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update

from .models import Conversation, EmailMessage, Message, Notification

router = APIRouter()


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    kind: str
    title: str
    body: str
    link: str | None
    read_at: datetime | None
    created_at: datetime


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    booking_id: uuid.UUID
    booking_code: str
    tenant_id: uuid.UUID
    guest_id: uuid.UUID
    guest_name: str
    listing_title: str
    last_message_at: datetime


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    sender_id: uuid.UUID | None
    sender_role: str
    body: str
    created_at: datetime


class MessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=5000)


def _audience(p: Principal):
    """A tenant-scoped token sees the workspace's notifications; otherwise the user's own."""
    if p.tenant_id:
        return Notification.tenant_id == p.tenant_id
    return Notification.user_id == p.user_id


@router.get("/notifications", response_model=list[NotificationOut], tags=["notifications"])
async def notifications(p: CurrentPrincipal, session: Session, unread: bool = False, limit: int = Query(default=50, le=200)):
    q = select(Notification).where(_audience(p))
    if unread:
        q = q.where(Notification.read_at.is_(None))
    return (await session.execute(q.order_by(Notification.created_at.desc()).limit(limit))).scalars().all()


@router.post("/notifications/{notification_id}/read", status_code=204, tags=["notifications"])
async def mark_read(notification_id: uuid.UUID, p: CurrentPrincipal, session: Session):
    await session.execute(update(Notification).where(Notification.id == notification_id, _audience(p)).values(read_at=utcnow()))
    await session.commit()


@router.post("/notifications/read-all", status_code=204, tags=["notifications"])
async def mark_all_read(p: CurrentPrincipal, session: Session):
    await session.execute(update(Notification).where(_audience(p), Notification.read_at.is_(None)).values(read_at=utcnow()))
    await session.commit()


async def _conversation(session, p: Principal, conversation_id) -> tuple[Conversation, str]:
    c = await session.get(Conversation, conversation_id)
    if c and p.tenant_id and c.tenant_id == p.tenant_id:
        return c, "host"
    if c and c.guest_id == p.user_id:
        return c, "guest"
    raise NotFound("Conversation not found")


@router.get("/conversations", response_model=list[ConversationOut], tags=["messaging"])
async def conversations(p: CurrentPrincipal, session: Session):
    cond = Conversation.tenant_id == p.tenant_id if p.tenant_id else Conversation.guest_id == p.user_id
    return (await session.execute(select(Conversation).where(cond).order_by(Conversation.last_message_at.desc()))).scalars().all()


@router.get("/conversations/by-booking/{booking_id}", response_model=ConversationOut, tags=["messaging"])
async def conversation_for_booking(booking_id: uuid.UUID, p: CurrentPrincipal, session: Session):
    c = (await session.execute(select(Conversation).where(Conversation.booking_id == booking_id))).scalar_one_or_none()
    if not c:
        raise NotFound("Messaging opens once the booking is confirmed")
    return (await _conversation(session, p, c.id))[0]


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageOut], tags=["messaging"])
async def messages(conversation_id: uuid.UUID, p: CurrentPrincipal, session: Session):
    await _conversation(session, p, conversation_id)
    return (await session.execute(select(Message).where(Message.conversation_id == conversation_id)
                                  .order_by(Message.created_at))).scalars().all()


@router.post("/conversations/{conversation_id}/messages", response_model=MessageOut, status_code=201, tags=["messaging"])
async def send_message(conversation_id: uuid.UUID, body: MessageIn, p: CurrentPrincipal, session: Session):
    c, role = await _conversation(session, p, conversation_id)
    m = Message(conversation_id=c.id, sender_id=p.user_id, sender_role=role, body=body.body)
    session.add(m)
    c.last_message_at = utcnow()
    if role == "host":
        session.add(Notification(user_id=c.guest_id, kind="message", title=f"New message about {c.booking_code}",
                                 body=body.body[:140], link=f"/trips/{c.booking_id}"))
    else:
        session.add(Notification(tenant_id=c.tenant_id, kind="message", title=f"{c.guest_name or 'Guest'} sent a message",
                                 body=body.body[:140], link=f"/inbox/{c.id}"))
    await session.commit()
    return m


@router.get("/admin/emails", tags=["admin"])
async def admin_emails(_: PlatformAdmin, session: Session, limit: int = 100):
    rows = (await session.execute(select(EmailMessage).order_by(EmailMessage.created_at.desc()).limit(min(limit, 500)))).scalars().all()
    return [{"id": r.id, "to": r.to, "subject": r.subject, "template": r.template, "status": r.status,
             "attempts": r.attempts, "created_at": r.created_at} for r in rows]
