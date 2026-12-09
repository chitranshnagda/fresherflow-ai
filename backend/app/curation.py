"""Validate and import listings sourced by an authorized editor."""
import argparse
import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import DEMO, Job, engine
from app.schemas import Short, Strict
from pydantic import AwareDatetime, Field, HttpUrl, TypeAdapter


class Notice(Strict):
    source_id: Short = Field(min_length=1)
    category: Literal["Placement drives", "Walk-ins", "Government", "Referrals"]
    title: str = Field(min_length=1, max_length=240)
    company: str = Field(min_length=1, max_length=160)
    location: str = Field(min_length=1, max_length=200)
    kind: Literal["Internship", "Full-time", "Unspecified"]
    mode: Literal["Remote", "Hybrid", "On-site", "Unspecified"]
    url: HttpUrl
    posted: AwareDatetime
    expires: AwareDatetime | None = None
    eligibility: str = Field(min_length=1, max_length=220)
    description: str = Field(min_length=1, max_length=16000)
    skills: list[Short] = Field(default_factory=list, max_length=60)


def import_file(source: str, path: Path) -> int:
    if DEMO:
        raise ValueError("Curated imports require the production database")
    allowed = {host.strip().lower() for host in os.getenv("CURATION_OFFICIAL_HOSTS", "").split(",") if host.strip()}
    if not source or len(source) > 90 or not allowed:
        raise ValueError("Provide a source name and configured official hosts")
    if path.stat().st_size > 5_000_000:
        raise ValueError("Import size exceeds 5 MB")
    notices = TypeAdapter(list[Notice]).validate_json(path.read_bytes())
    now = datetime.now(UTC)
    rows = []
    for notice in notices:
        url = urlsplit(str(notice.url))
        if url.scheme != "https" or url.hostname not in allowed or url.username or url.password or url.port not in {None, 443}:
            raise ValueError(f"Unofficial application URL for notice {notice.source_id}")
        if len(str(notice.url)) > 2000 or notice.posted > now:
            raise ValueError(f"Invalid URL length or posting date for notice {notice.source_id}")
        row = notice.model_dump(exclude={"source_id", "expires"})
        row.update(
            id=hashlib.sha256(f"curated:{source}:{notice.source_id}".encode()).hexdigest(),
            source=f"curated:{source}", url=str(notice.url), posted=notice.posted.astimezone(UTC).isoformat(),
            verified=now.isoformat(), active=notice.expires is None or notice.expires > now,
            deadline=notice.expires.astimezone(UTC).isoformat() if notice.expires else None,
            demo=False,
        )
        rows.append(row)
    with Session(engine) as db, db.begin():
        for row in rows:
            statement = insert(Job).values(**row, first_seen=now.isoformat())
            db.execute(statement.on_conflict_do_update(index_elements=["id"], set_=row))
    return len(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps({"imported": import_file(args.source, args.path)}))
    except ValueError as error:
        parser.error(str(error))
