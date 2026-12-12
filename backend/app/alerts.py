import hashlib
import logging
import os
import smtplib
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import AlertPreference, Job, MessageSubscription, Workspace, engine
from app.mail import email_transport, send_email
from app.matching import compatibility, meets_pay
from app.messaging import deliver_message, enabled
from app.schemas import WorkspaceState

log = logging.getLogger(__name__)
INTERVAL = {"instant": timedelta(minutes=5), "daily": timedelta(days=1), "weekly": timedelta(days=7)}


def send_due():
    if not email_transport():
        return
    now = datetime.now(UTC)
    with Session(engine) as db:
        subjects = db.scalars(select(AlertPreference.subject)).all()
    with httpx.Client(timeout=12) as client:
        for subject in subjects:
            with Session(engine) as db, db.begin():
                alert = db.scalar(
                    select(AlertPreference).where(AlertPreference.subject == subject).with_for_update(skip_locked=True),
                )
                if not alert:
                    continue
                end = datetime.fromisoformat(alert.since) + INTERVAL[alert.cadence]
                if now < end:
                    continue
                matches = matching_jobs(db, subject, alert.since, end)
                if matches:
                    identifier = hashlib.sha256(f"{subject}:{alert.since}".encode()).hexdigest()
                    links = "\n\n".join(f"{job.title} · {job.company}\n{job.url}" for job in matches)
                    try:
                        send_email(client, alert.email, links, identifier)
                    except (httpx.HTTPError, OSError, smtplib.SMTPException, ValueError, KeyError):
                        log.warning("A job digest was not accepted by the email provider")
                        continue
                alert.since = end.isoformat()


def matching_jobs(db: Session, subject: str, since: str, end: datetime) -> list[Job]:
    row = db.get(Workspace, subject)
    state = WorkspaceState.model_validate(row.data) if row else WorkspaceState()
    blocked = {company.casefold() for company in state.blacklist}
    jobs = db.scalars(select(Job).where(
        Job.active.is_(True), Job.demo.is_(False), Job.first_seen > since,
        Job.first_seen <= end.isoformat(),
        (Job.deadline.is_(None)) | (Job.deadline > datetime.now(UTC).isoformat()),
    ).order_by(Job.first_seen, Job.id))
    return [
        job for job in jobs if job.company.casefold() not in blocked and meets_pay(job, state.profile)
        and (compatibility(job, state.profile)["score"] or 0) >= 50
    ][:12]


def send_message_alerts():
    now = datetime.now(UTC)
    with Session(engine) as db:
        keys = db.execute(select(MessageSubscription.subject, MessageSubscription.channel).where(
            MessageSubscription.destination.is_not(None),
        )).all()
    summary = {"linked": 0, "due": 0, "matched": 0, "sent": 0, "failed": 0}
    with httpx.Client(timeout=12) as client:
        for subject, channel in keys:
            if channel == "telegram":
                if not os.getenv("TELEGRAM_BOT_TOKEN"):
                    continue
            elif not enabled(channel):
                continue
            summary["linked"] += 1
            with Session(engine) as db, db.begin():
                subscription = db.get(MessageSubscription, (subject, channel), with_for_update=True)
                if not subscription or not subscription.destination:
                    continue
                if now < datetime.fromisoformat(subscription.since) + INTERVAL["daily"]:
                    continue
                summary["due"] += 1
                jobs = matching_jobs(db, subject, subscription.since, now)
                if jobs:
                    summary["matched"] += 1
                    try:
                        deliver_message(client, subscription, jobs)
                    except (httpx.HTTPError, ValueError, KeyError):
                        summary["failed"] += 1
                        log.warning("A digest was not accepted by %s", channel)
                        continue
                    summary["sent"] += 1
                subscription.since = now.isoformat()
    return summary
