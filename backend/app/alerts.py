import hashlib
import logging
import os
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import AlertPreference, Job, Workspace, engine
from app.matching import compatibility, meets_pay
from app.schemas import WorkspaceState

log = logging.getLogger(__name__)
INTERVAL = {"instant": timedelta(minutes=5), "daily": timedelta(days=1), "weekly": timedelta(days=7)}


def send_due():
    key, sender = os.getenv("RESEND_API_KEY"), os.getenv("ALERT_FROM")
    if not key or not sender:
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
                row = db.get(Workspace, subject)
                state = WorkspaceState.model_validate(row.data) if row else WorkspaceState()
                blocked = {company.casefold() for company in state.blacklist}
                jobs = db.scalars(select(Job).where(
                    Job.active.is_(True), Job.demo.is_(False),
                    Job.first_seen > alert.since, Job.first_seen <= end.isoformat(),
                ).order_by(Job.first_seen, Job.id))
                matches = [
                    job for job in jobs if job.company.casefold() not in blocked and meets_pay(job, state.profile)
                    and (compatibility(job, state.profile)["score"] or 0) >= 50
                ][:12]
                if matches:
                    identifier = hashlib.sha256(f"{subject}:{alert.since}".encode()).hexdigest()
                    links = "\n\n".join(f"{job.title} · {job.company}\n{job.url}" for job in matches)
                    try:
                        response = client.post(
                            "https://api.resend.com/emails",
                            headers={"Authorization": f"Bearer {key}", "Idempotency-Key": identifier},
                            json={"from": sender, "to": [alert.email], "subject": "New FresherFlow job matches", "text": links},
                        )
                        response.raise_for_status()
                    except httpx.HTTPError:
                        log.warning("A job digest was not accepted by the email provider")
                        continue
                alert.since = end.isoformat()
