from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
import os
from typing import Annotated
from urllib.parse import urlsplit

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from sqlalchemy import delete, func, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.ai import generate
from app.auth import claims_for, identity, rate_limit, verified_email
from app.db import DEMO, AlertPreference, AuditEvent, Base, Job, MessageSubscription, Workspace, engine, session
from app.fixtures import seed
from app.mail import email_transport
from app.matching import compatibility, meets_pay
from app.messaging import router as messaging_router
from app.nlp import ModelUnavailable, embed, extract_resume
from app.schemas import AIRequest, AlertRequest, LinkRequest, ResumeText, Search, SemanticSearch, WorkspaceState


@asynccontextmanager
async def lifespan(_: FastAPI):
    if DEMO:
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            seed(db)
    yield


app = FastAPI(title="FresherFlow API", version="1.0", lifespan=lifespan, dependencies=[Depends(rate_limit)])
app.include_router(messaging_router)
Db = Annotated[Session, Depends(session)]
Subject = Annotated[str, Depends(identity)]


@app.middleware("http")
async def bound_body(request: Request, next_handler):
    if request.method in {"POST", "PUT", "PATCH"}:
        from fastapi.responses import JSONResponse
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > 256_000:
                return JSONResponse(status_code=413, content={"detail": "Request is too large"})
        request._body = bytes(body)
    return await next_handler(request)


def state(db: Session, subject: str) -> tuple[Workspace | None, WorkspaceState]:
    row = db.get(Workspace, subject)
    return row, WorkspaceState.model_validate(row.data) if row else WorkspaceState()


def audit(db: Session, subject: str | None, action: str) -> None:
    db.add(AuditEvent(subject=subject, action=action, occurred=datetime.now(UTC).isoformat()))


def serialize(job: Job) -> dict:
    fields = (
        "id", "title", "company", "location", "mode", "kind", "source", "url", "posted",
        "verified", "description", "skills", "salary", "currency", "period",
        "eligibility", "category", "demo", "active", "deadline",
    )
    result = {field: getattr(job, field) for field in fields}
    if job.deadline and job.deadline <= datetime.now(UTC).isoformat():
        result["active"] = False
    return result


@app.get("/api/v1/health")
def health(db: Db):
    db.execute(select(1)).scalar_one()
    tables = set(inspect(db.connection()).get_table_names())
    expected = set(Base.metadata.tables)
    if expected <= tables:
        schema = "ready"
    elif (expected | {"alembic_version"}) & tables:
        schema = "incomplete"
    else:
        schema = "missing"
    has_listings = None
    if schema == "ready":
        now = datetime.now(UTC).isoformat()
        catalog = select(Job.id).where(
            Job.demo.is_(DEMO), Job.active.is_(True),
            (Job.deadline.is_(None)) | (Job.deadline > now),
        ).limit(1)
        has_listings = db.scalar(catalog) is not None
    return {"status": "ok", "demo": DEMO, "schema": schema, "has_listings": has_listings}


@app.get("/api/v1/workspace")
def get_workspace(db: Db, subject: Subject):
    row, value = state(db, subject)
    return {"revision": row.revision if row else 0, "data": value}


@app.put("/api/v1/workspace")
def put_workspace(value: WorkspaceState, db: Db, subject: Subject, if_match: Annotated[int, Header()]):
    row, _ = state(db, subject)
    if if_match != (row.revision if row else 0):
        raise HTTPException(409, "Your workspace changed. Refresh and try again.")
    if row is None:
        row = Workspace(subject=subject, data=value.model_dump())
        db.add(row)
    else:
        row.data = value.model_dump()
    audit(db, subject, "workspace.updated")
    try:
        db.commit()
    except (StaleDataError, IntegrityError) as exc:
        raise HTTPException(409, "Your workspace changed. Refresh and try again.") from exc
    return {"revision": row.revision, "data": value}


@app.delete("/api/v1/workspace", status_code=204)
def delete_workspace(db: Db, subject: Subject):
    row = db.get(Workspace, subject)
    alert = db.get(AlertPreference, subject)
    if alert:
        db.delete(alert)
    if row:
        db.delete(row)
    db.execute(delete(MessageSubscription).where(MessageSubscription.subject == subject))
    db.execute(delete(AuditEvent).where(AuditEvent.subject == subject))
    audit(db, None, "workspace.deleted")
    db.commit()


@app.get("/api/v1/jobs")
def jobs(db: Db, subject: Subject, filters: Annotated[Search, Depends()], limit: int = 100):
    _, value = state(db, subject)
    blacklist = {company.casefold() for company in value.blacklist}
    statement = select(Job).where(Job.demo.is_(DEMO), Job.active.is_(True))
    now = datetime.now(UTC).isoformat()
    statement = statement.where((Job.deadline.is_(None)) | (Job.deadline > now))
    if filters.category:
        statement = statement.where(Job.category == filters.category)
    if filters.kind:
        statement = statement.where(Job.kind == filters.kind)
    if filters.mode:
        statement = statement.where(Job.mode == filters.mode)
    matches = []
    seen_links = set()
    for job in db.scalars(statement.order_by(Job.posted.desc().nulls_last(), Job.id)):
        if job.company.casefold() in blacklist:
            continue
        haystack = " ".join([job.title, job.company, job.location, *job.skills]).casefold()
        if not all(word in haystack for word in filters.query.casefold().split()):
            continue
        if filters.location.casefold() not in job.location.casefold():
            continue
        match = compatibility(job, value.profile)
        if filters.recommended and ((match["score"] or 0) < 50 or not meets_pay(job, value.profile)):
            continue
        if job.url:
            url = urlsplit(job.url)
            # Keep query parameters, since some boards identify postings there.
            link = (url.hostname, url.path.rstrip("/"), url.query)
            if link in seen_links:
                continue
            seen_links.add(link)
        matches.append({**serialize(job), "match": match})
    return sorted(matches, key=lambda job: -(job["match"]["score"] or 0))[:min(100, max(1, limit))]


@app.get("/api/v1/jobs/{job_id}")
def job_detail(job_id: str, db: Db, subject: Subject):
    job = db.get(Job, job_id)
    if not job or job.demo != DEMO:
        raise HTTPException(404, "Job not found")
    _, value = state(db, subject)
    return {**serialize(job), "match": compatibility(job, value.profile)}


@app.post("/api/v1/ai")
def ai(payload: AIRequest, db: Db, subject: Subject):
    _, value = state(db, subject)
    job = job_detail(payload.job_id, db, subject) if payload.job_id else None
    try:
        return {"text": generate(payload, value.profile, job)}
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
    except (httpx.HTTPError, KeyError, IndexError, ValueError, TypeError) as exc:
        raise HTTPException(502, "The AI provider returned an error") from exc


@app.post("/api/v1/link-risk")
def risk(payload: LinkRequest, _: Subject):
    url = urlsplit(str(payload.url))
    host = url.hostname or ""
    flags = []
    if url.scheme != "https":
        flags.append("The link does not use HTTPS")
    if url.username or url.password:
        flags.append("The link contains embedded credentials")
    if "xn--" in host:
        flags.append("The hostname uses an internationalized encoding")
    if host in {"bit.ly", "t.co", "tinyurl.com"}:
        flags.append("A URL shortener obscures the final destination")
    return {"flags": flags, "host": host, "scope": "URL structure only. Confirm the posting on the employer's official careers site."}


@app.get("/api/v1/insights")
def insights(db: Db, _: Subject):
    from collections import Counter, defaultdict

    skills = Counter()
    pay = defaultdict(list)
    total = 0
    for job in db.scalars(select(Job).where(Job.active.is_(True), Job.demo.is_(DEMO))):
        total += 1
        skills.update(set(job.skills))
        period = {"Internship": "month", "Full-time": "year"}.get(job.kind)
        if period and job.salary and job.currency == "INR" and job.period == period:
            pay[job.kind].append(job.salary)
    trends = []
    if not DEMO:
        today = datetime.now(UTC).date()
        first_week = today - timedelta(days=today.weekday() + 49)
        buckets = {first_week + timedelta(weeks=index): 0 for index in range(8)}
        for timestamp in db.scalars(select(Job.first_seen).where(
            Job.demo.is_(False), Job.first_seen >= first_week.isoformat(),
        )):
            try:
                day = datetime.fromisoformat(timestamp).astimezone(UTC).date()
            except (TypeError, ValueError):
                continue
            week = day - timedelta(days=day.weekday())
            if week in buckets and day <= today:
                buckets[week] += 1
        if any(buckets.values()):
            trends = [{"week": week.isoformat(), "count": count} for week, count in buckets.items()]
    return {
        "total": total,
        "trends": trends,
        "skills": [{"skill": skill, "count": count} for skill, count in skills.most_common(8)],
        "compensation": [
            {"kind": kind, "average": round(sum(values) / len(values)), "sample": len(values)}
            for kind, values in sorted(pay.items())
        ],
    }


@app.get("/api/v1/alerts")
def get_alerts(db: Db, subject: Subject):
    row = db.get(AlertPreference, subject)
    return {
        "cadence": row.cadence if row else "off",
        "available": not DEMO and email_transport() is not None,
    }


@app.put("/api/v1/alerts")
def set_alerts(payload: AlertRequest, db: Db, claims: Annotated[dict, Depends(claims_for)]):
    row = db.get(AlertPreference, claims["sub"])
    if payload.cadence == "off":
        if row:
            db.delete(row)
            audit(db, claims["sub"], "alerts.disabled")
            db.commit()
        return get_alerts(db, claims["sub"])
    if DEMO:
        raise HTTPException(503, "Email preferences are unavailable in the demo workspace")
    email = verified_email(claims)
    since = datetime.now(UTC).isoformat()
    if row:
        row.email, row.cadence, row.since = email, payload.cadence, since
    else:
        db.add(AlertPreference(subject=claims["sub"], email=email, cadence=payload.cadence, since=since))
    audit(db, claims["sub"], "alerts.updated")
    try:
        db.commit()
    except IntegrityError as exc:
        raise HTTPException(409, "Alert preferences changed. Try again.") from exc
    return get_alerts(db, claims["sub"])


@app.get("/api/v1/admin/status")
def admin_status(db: Db, claims: Annotated[dict, Depends(claims_for)]):
    metadata = claims.get("app_metadata") or {}
    if not isinstance(metadata, dict) or metadata.get("role") != "admin" or claims.get("aal") != "aal2":
        raise HTTPException(403, "Administrator session with MFA required")
    active = db.scalar(select(func.count()).select_from(Job).where(Job.active.is_(True), Job.demo.is_(False)))
    expired = db.scalar(select(func.count()).select_from(Job).where(Job.active.is_(False), Job.demo.is_(False)))
    return {
        "database": "ok",
        "workers_configured": bool(os.getenv("REDIS_URL")),
        "active_jobs": active,
        "inactive_jobs": expired,
        "workspaces": db.scalar(select(func.count()).select_from(Workspace)),
        "audit_events": db.scalar(select(func.count()).select_from(AuditEvent)),
        "last_job_verification": db.scalar(select(func.max(Job.verified)).where(Job.demo.is_(False))),
    }


@app.post("/api/v1/resume/analyze")
def parse_resume(payload: ResumeText, _: Subject):
    return extract_resume(payload.text)


@app.post("/api/v1/semantic-search")
def semantic_search(payload: SemanticSearch, db: Db, subject: Subject):
    if db.bind is None or db.bind.dialect.name != "postgresql":
        raise HTTPException(503, "Semantic search requires a configured PostgreSQL index")
    try:
        vector = embed([payload.query])[0]
    except ModelUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    _, value = state(db, subject)
    statement = select(Job).where(
        Job.active.is_(True), Job.demo.is_(False), Job.embedding.is_not(None),
        (Job.deadline.is_(None)) | (Job.deadline > datetime.now(UTC).isoformat()),
    )
    if value.blacklist:
        statement = statement.where(func.lower(Job.company).not_in([company.lower() for company in value.blacklist]))
    statement = statement.order_by(Job.embedding.cosine_distance(vector), Job.id).limit(30)
    return [{**serialize(job), "match": compatibility(job, value.profile)} for job in db.scalars(statement)]
