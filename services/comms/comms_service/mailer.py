import asyncio
import logging
import smtplib
from email.message import EmailMessage as Mime

from platform_common.db import utcnow
from sqlalchemy import select

from .models import EmailMessage

log = logging.getLogger("comms.mailer")
MAX_ATTEMPTS = 5


def _send_smtp(settings, msg: EmailMessage) -> None:
    m = Mime()
    m["From"], m["To"], m["Subject"] = settings.email_from, msg.to, msg.subject
    m.set_content(msg.body)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as s:
        s.send_message(m)


async def flush_emails(app) -> int:
    settings = app.state.settings
    async with app.state.db.sessionmaker() as session:
        rows = (await session.execute(select(EmailMessage).where(EmailMessage.status == "queued")
                                      .order_by(EmailMessage.created_at).limit(50).with_for_update(skip_locked=True))).scalars().all()
        for msg in rows:
            msg.attempts += 1
            try:
                if settings.email_backend == "smtp":
                    await asyncio.to_thread(_send_smtp, settings, msg)
                else:
                    log.info("EMAIL to=%s subject=%s", msg.to, msg.subject)
                msg.status, msg.sent_at, msg.error = "sent", utcnow(), None
            except Exception as exc:
                msg.error = str(exc)[:500]
                if msg.attempts >= MAX_ATTEMPTS:
                    msg.status = "failed"
        await session.commit()
        return len(rows)
