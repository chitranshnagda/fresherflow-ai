import logging
import os
from datetime import UTC, datetime

import httpx
from celery import Celery
from sqlalchemy import case, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.alerts import send_due, send_message_alerts
from app.db import DEMO, Job, engine
from app.nlp import embed
from app.providers import configured

log = logging.getLogger(__name__)
celery = Celery("fresherflow", broker=os.getenv("REDIS_URL", "redis://redis:6379/0"))
celery.conf.update(
    task_ignore_result=True,
    task_serializer="json",
    accept_content=["json"],
    task_soft_time_limit=240,
    task_time_limit=270,
    beat_schedule={
        "refresh-authorized-boards": {"task": "jobs.refresh", "schedule": 900.0},
        "send-due-alerts": {"task": "alerts.send", "schedule": 300.0},
    },
)


@celery.task(name="jobs.refresh", autoretry_for=(httpx.HTTPError,), retry_backoff=True, max_retries=3)
def refresh_jobs():
    if DEMO:
        return
    with Session(engine) as db, db.begin():
        db.execute(update(Job).where(Job.active.is_(True), Job.deadline <= datetime.now(UTC).isoformat()).values(active=False))
    failures = []
    with httpx.Client(timeout=12, follow_redirects=False) as client:
        for adapter in configured():
            try:
                rows = adapter.fetch(client)
            except httpx.HTTPError as exc:
                log.warning("Board fetch failed for %s", adapter.namespace)
                failures.append(exc)
                continue
            log.info("%s: %s eligible listings to write.", adapter.namespace, len(rows))
            with Session(engine) as db, db.begin():
                if adapter.snapshot:
                    existing = select(Job).where(Job.source == adapter.namespace, Job.active.is_(True))
                    seen = {row["id"] for row in rows}
                    for job in db.scalars(existing):
                        if job.id not in seen:
                            job.active = False
                for row in rows:
                    statement = insert(Job).values(**row, first_seen=row["verified"])
                    db.execute(statement.on_conflict_do_update(
                        index_elements=["id"], set_={
                            **row,
                            "embedding": case(
                                (Job.title == row["title"], case(
                                    (Job.description == row["description"], Job.embedding), else_=None,
                                )), else_=None,
                            ),
                        },
                    ))
    if os.getenv("SENTENCE_MODEL_PATH"):
        with Session(engine) as db, db.begin():
            pending = db.scalars(select(Job).where(
                Job.active.is_(True), Job.demo.is_(False), Job.embedding.is_(None),
            ).order_by(Job.id).limit(100)).all()
            if pending:
                texts = [f"{job.title} {job.description[:4000]}" for job in pending]
                for job, vector in zip(pending, embed(texts), strict=True):
                    job.embedding = vector
    if failures:
        raise failures[0]


@celery.task(name="alerts.send")
def send_alerts():
    if not DEMO:
        send_due()
        send_message_alerts()
