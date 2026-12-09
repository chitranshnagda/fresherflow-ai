import hashlib
import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from html.parser import HTMLParser
from typing import Protocol
from urllib.parse import urlsplit

import httpx

from app.matching import SKILLS

EARLY_CAREER = re.compile(r"\b(intern(?:ship)?|junior|fresher|graduate|entry[- ]level|trainee)\b", re.I)
SENIOR = re.compile(r"\b(senior|principal|staff|lead|manager|director)\b", re.I)
EXPERIENCED = re.compile(r"\b[2-9]\d?\s*\+?\s+years? (?:of )?(?:professional |industry |relevant )?experience\b", re.I)
SLUG = re.compile(r"^[a-zA-Z0-9_-]{1,80}$")


class TextOnly(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lines: list[str] = []

    def handle_data(self, data: str):
        self.lines.append(data.strip())


def normalize_text(html: str) -> str:
    parser = TextOnly()
    parser.feed(html)
    return " ".join(filter(None, parser.lines))[:16000]


def valid_url(url: str, hosts: set[str]) -> bool:
    try:
        parts = urlsplit(url)
        return (
            parts.scheme == "https" and parts.hostname in hosts and not parts.username
            and not parts.password and parts.port in {None, 443} and len(url) <= 2000
        )
    except (TypeError, ValueError):
        return False


class Adapter(Protocol):
    namespace: str

    def fetch(self, client: httpx.Client) -> list[dict]: ...


@dataclass
class Board:
    provider: str
    slug: str

    @property
    def namespace(self) -> str:
        return f"{self.provider}:{self.slug}"

    def fetch(self, client: httpx.Client) -> list[dict]:
        if self.provider == "greenhouse":
            response = client.get(f"https://boards-api.greenhouse.io/v1/boards/{self.slug}/jobs", params={"content": "true"})
        else:
            response = client.get(f"https://api.lever.co/v0/postings/{self.slug}", params={"mode": "json"})
        response.raise_for_status()
        payload = response.json()
        rows = payload["jobs"] if self.provider == "greenhouse" else payload
        if not isinstance(rows, list):
            raise ValueError("Unexpected provider response")
        return [result for row in rows if (result := self.normalize(row))]

    def normalize(self, row: dict) -> dict | None:
        greenhouse = self.provider == "greenhouse"
        title = row.get("title" if greenhouse else "text", "").strip()
        url = row.get("absolute_url" if greenhouse else "applyUrl") or ""
        hosts = (
            {"boards.greenhouse.io", "job-boards.greenhouse.io"}
            if greenhouse else {"jobs.lever.co", "jobs.eu.lever.co"}
        )
        if not title or not row.get("id") or not valid_url(url, hosts):
            return None
        if urlsplit(url).path.split("/")[1:2] != [self.slug]:
            return None
        if not EARLY_CAREER.search(title) or SENIOR.search(title):
            return None
        description = normalize_text((row.get("content" if greenhouse else "descriptionPlain") or ""))
        if EXPERIENCED.search(description):
            return None
        categories = row.get("categories") or {}
        location = (row.get("location") or {}).get("name", "") if greenhouse else categories.get("location", "")
        kind = "Internship" if re.search(r"\bintern(?:ship)?\b", title, re.I) else ""
        commitment = (categories.get("commitment") or "").casefold()
        metadata = {entry.get("name", "").casefold(): entry.get("value") for entry in (row.get("metadata") or []) if isinstance(entry, dict)}
        if not kind and (commitment in {"full-time", "full time"} or str(metadata.get("employment type")).casefold() in {"full time", "full-time"}):
            kind = "Full-time"
        mode = (row.get("workplaceType") or str(metadata.get("workplace type") or "")).casefold()
        mode = {"remote": "Remote", "hybrid": "Hybrid", "on-site": "On-site", "onsite": "On-site"}.get(mode, "Unspecified")
        posted = row.get("first_published") if greenhouse else None
        if not greenhouse and isinstance(row.get("createdAt"), (int, float)):
            posted = datetime.fromtimestamp(row["createdAt"] / 1000, UTC).isoformat()
        fingerprint = f"{self.namespace}:{row['id']}"
        skills = [skill for skill in SKILLS if re.search(r"(?<!\w)" + re.escape(skill) + r"(?!\w)", description, re.I)]
        pay = row.get("salaryRange") or {}
        salary = pay.get("min")
        period = {"per-year": "year", "per-month": "month", "year": "year", "month": "month"}.get(pay.get("interval"))
        if not isinstance(salary, int) or salary < 1 or salary >= 2**31 or not period:
            salary = None
        return {
            "id": hashlib.sha256(fingerprint.encode()).hexdigest(), "source": self.namespace,
            "title": title[:240], "company": (row.get("company_name") or self.slug)[:160],
            "location": (location or "Unspecified")[:200], "mode": mode, "kind": kind or "Unspecified",
            "url": url, "description": description, "posted": posted, "skills": skills,
            "verified": datetime.now(UTC).isoformat(), "salary": salary,
            "currency": str(pay.get("currency", ""))[:8] or None, "period": period,
            "eligibility": "Early-career title and experience screen. Confirm the employer’s requirements.",
            "category": "Jobs", "active": True, "demo": False,
        }


def configured() -> list[Adapter]:
    boards: list[Adapter] = []
    for provider in ("greenhouse", "lever"):
        slugs = os.getenv(f"{provider.upper()}_BOARDS", "").split(",")
        for slug in dict.fromkeys(value.strip() for value in slugs):
            if slug and not SLUG.fullmatch(slug):
                raise ValueError(f"Invalid {provider} board slug")
            if slug:
                boards.append(Board(provider, slug))
    return boards
