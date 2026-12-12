import hashlib
import logging
import os
import re
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from html.parser import HTMLParser
from typing import Protocol
from urllib.parse import urlsplit

import httpx

from app.matching import SKILLS

EARLY_CAREER = re.compile(r"\b(intern(?:ship)?|junior|fresher|graduate|entry[- ]level|trainee)\b", re.I)
SENIOR = re.compile(r"\b(senior|principal|staff|lead|manager|director)\b", re.I)
EXPERIENCED = re.compile(r"\b[2-9]\d?\s*\+?\s+years? (?:of )?(?:professional |industry |relevant )?experience\b", re.I)
log = logging.getLogger(__name__)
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


def valid_url(url: str, hosts: set[str] | frozenset[str]) -> bool:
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
    snapshot: bool

    def fetch(self, client: httpx.Client) -> list[dict]: ...


@dataclass
class Board:
    provider: str
    slug: str
    snapshot: bool = True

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
    if os.getenv("JOB_SYNC_SOURCE") == "jsearch":
        return [feed for feed in configured_search_feeds() if feed.namespace == "jsearch"]
    boards: list[Adapter] = []
    for provider in ("greenhouse", "lever"):
        slugs = os.getenv(f"{provider.upper()}_BOARDS", "").split(",")
        for slug in dict.fromkeys(value.strip() for value in slugs):
            if slug and not SLUG.fullmatch(slug):
                raise ValueError(f"Invalid {provider} board slug")
            if slug:
                boards.append(Board(provider, slug))
    if os.getenv("JOBICY_ENABLED", "").lower() == "true":
        geo = os.getenv("JOBICY_GEO", "").strip()
        boards.append(JobicyFeed(geo="" if geo == "all" else geo))
    return [*boards, *configured_search_feeds()]


@dataclass
class SearchFeed:
    namespace: str
    query: str
    key: str
    hosts: set[str]
    app_id: str = ""
    country: str = "in"
    snapshot: bool = False
    board_hosts: frozenset[str] = frozenset()

    def fetch(self, client: httpx.Client) -> list[dict]:
        try:
            return self.fetch_results(client)
        except httpx.HTTPStatusError as error:
            status = error.response.status_code
            if self.namespace == "linkedin_job_api" and status == 429:
                log.warning("LinkedIn API monthly quota reached; skipping this optional feed.")
                return []
            explanation = {
                400: "Check provider search parameters.",
                401: "Check the API key.",
                403: "Check the API key and the provider subscription for that app.",
                429: "Wait for the provider rate limit or quota to reset.",
            }.get(status, "Check provider status and try again later.")
            if self.namespace in {"linkedin_job_api", "indeed46"}:
                try:
                    detail = error.response.json()
                    detail = detail.get("message", detail.get("detail", detail.get("error", ""))) if isinstance(detail, dict) else ""
                    if isinstance(detail, list):
                        detail = "; ".join(str(item.get("msg", "")) for item in detail if isinstance(item, dict))
                    if isinstance(detail, str):
                        log.warning("%s provider error: %s", self.namespace, detail.replace(self.key, "[redacted]")[:300])
                except ValueError:
                    pass
            log.warning("%s returned HTTP %s. %s", self.namespace, status, explanation)
            raise httpx.RequestError(f"Search feed {self.namespace} failed with HTTP {status}") from None
        except httpx.RequestError:
            log.warning("%s request failed before an HTTP response was available.", self.namespace)
            raise httpx.RequestError(f"Search feed {self.namespace} could not be reached") from None
        except (KeyError, TypeError, ValueError):
            log.warning("%s returned an unexpected response format.", self.namespace)
            raise httpx.RequestError(f"Search feed {self.namespace} returned an invalid response") from None

    def fetch_results(self, client: httpx.Client) -> list[dict]:
        if self.namespace == "adzuna":
            response = client.get(
                f"https://api.adzuna.com/v1/api/jobs/{self.country}/search/1",
                params={"app_id": self.app_id, "app_key": self.key, "what": self.query, "results_per_page": 50},
            )
            result_key = "results"
        elif self.namespace == "indeed46":
            response = client.get(
                "https://indeed46.p.rapidapi.com/job",
                headers={
                    "X-RapidAPI-Key": self.key,
                    "X-RapidAPI-Host": "indeed46.p.rapidapi.com",
                },
                params={"start": 1, "end": 7, "country": "IN", "sort": -1, "page_size": 27},
                timeout=httpx.Timeout(30, connect=8),
            )
            response.raise_for_status()
            payload = response.json()
            rows = payload if isinstance(payload, list) else next(
                (payload.get(field) for field in ("jobs", "results", "data", "items") if isinstance(payload.get(field), list)),
                None,
            ) if isinstance(payload, dict) else None
            if rows is None:
                log.info("Indeed API response fields: %s", ", ".join(
                    key for key in sorted(payload) if re.fullmatch(r"[A-Za-z_]{1,40}", key)
                ) if isinstance(payload, dict) else type(payload).__name__)
                raise ValueError("Unexpected Indeed response")
            accepted = [job for row in rows if isinstance(row, dict) and (job := self.normalize(row))]
            log.info("Indeed API returned %s rows; %s passed import rules.", len(rows), len(accepted))
            if rows and not accepted and isinstance(rows[0], dict):
                log.info("Indeed API job fields: %s", ", ".join(
                    key for key in sorted(rows[0]) if re.fullmatch(r"[A-Za-z_]{1,40}", key)
                ))
            return accepted
        elif self.namespace == "linkedin_job_api":
            response = client.get(
                "https://linkedin-job-search-api.p.rapidapi.com/active-jb",
                headers={
                    "X-RapidAPI-Key": self.key,
                    "X-RapidAPI-Host": "linkedin-job-search-api.p.rapidapi.com",
                },
                params={
                    "time_frame": "7d",
                    "location": "India",
                    "limit": 100,
                    "offset": 0,
                    "description_format": "text",
                },
                timeout=httpx.Timeout(30, connect=8),
            )
            response.raise_for_status()
            payload = response.json()
            rows = payload if isinstance(payload, list) else payload.get("data", payload.get("jobs", []))
            if not isinstance(rows, list):
                raise ValueError("Unexpected LinkedIn search response")
            accepted = [job for row in rows if isinstance(row, dict) and (job := self.normalize(row))]
            log.info("LinkedIn API returned %s rows; %s passed import rules.", len(rows), len(accepted))
            if rows and not accepted and isinstance(rows[0], dict):
                log.info("LinkedIn API fields: %s", ", ".join(
                    key for key in sorted(rows[0]) if re.fullmatch(r"[A-Za-z_]{1,40}", key)
                ))
                log.info("LinkedIn API screening counts: %s", dict(Counter(
                    key for row in rows if isinstance(row, dict) for key, passed in {
                        "early_title": bool(EARLY_CAREER.search(str(row.get("title") or ""))),
                        "organization": bool(row.get("organization")),
                        "india_country": bool(re.search(r"\b(?:india|in)\b", str(row.get("countries_derived") or ""), re.I)),
                        "india_location": bool(re.search(r"\bindia\b", str(row.get("locations") or row.get("locations_normalized") or ""), re.I)),
                        "posted_date": bool(row.get("date_posted")),
                    }.items() if passed
                )))
                log.info("LinkedIn API URL hosts: %s", dict(Counter(
                    urlsplit(str(row.get("url") or "")).hostname
                    for row in rows if isinstance(row, dict) and isinstance(row.get("url"), str)
                ).most_common(8)))
            return accepted
        elif self.namespace == "jsearch":
            entries = {}
            for query in self.query.splitlines():
                response = client.get(
                    "https://jsearch.p.rapidapi.com/search-v2",
                    headers={"X-RapidAPI-Key": self.key, "X-RapidAPI-Host": "jsearch.p.rapidapi.com"},
                    params={"query": query, "country": self.country, "num_pages": 1},
                    timeout=httpx.Timeout(30, connect=8),
                )
                response.raise_for_status()
                payload = response.json()
                rows = payload.get("data") if isinstance(payload, dict) else payload
                if isinstance(rows, dict):
                    rows = rows.get("jobs", rows.get("results"))
                if not isinstance(rows, list) and isinstance(payload, dict):
                    rows = payload.get("jobs", payload.get("results"))
                if not isinstance(rows, list):
                    keys = sorted(key for key in payload if re.fullmatch(r"[A-Za-z_]{1,32}", key)) if isinstance(payload, dict) else []
                    log.warning("JSearch response shape: %s, fields: %s", type(payload).__name__, ", ".join(keys[:12]))
                    raise ValueError("Unexpected search feed response")
                objects = [row for row in rows if isinstance(row, dict)]
                accepted = [job for row in objects if (job := self.normalize(row))]
                log.info("JSearch returned %s rows; %s passed import rules.", len(rows), len(accepted))
                if objects and not accepted:
                    sample_keys = sorted(key for key in objects[0] if re.fullmatch(r"[A-Za-z_]{1,40}", key))
                    hosts = Counter()
                    direct_hosts = Counter()
                    for row in objects:
                        url = row.get("job_apply_link") or row.get("apply_url") or row.get("url") or ""
                        try:
                            host = urlsplit(str(url)).hostname
                        except ValueError:
                            continue
                        if host and re.fullmatch(r"[a-z0-9.-]{1,120}", host):
                            hosts[host] += 1
                    log.info("JSearch fields: %s", ", ".join(sample_keys[:55]))
                    log.info("JSearch application host counts: %s", dict(hosts.most_common(12)))
                    for row in objects:
                        options = row.get("apply_options")
                        if not isinstance(options, list):
                            continue
                        for option in options:
                            if not isinstance(option, dict) or option.get("is_direct") is not True:
                                continue
                            try:
                                host = urlsplit(str(option.get("apply_link") or "")).hostname
                            except ValueError:
                                continue
                            if host and re.fullmatch(r"[a-z0-9.-]{1,120}", host):
                                direct_hosts[host] += 1
                    log.info("JSearch alternative direct application host counts: %s", dict(direct_hosts.most_common(12)))
                    log.info("JSearch direct links reported: %s", sum(row.get("job_apply_is_direct") is True for row in objects))
                entries.update((job["id"], job) for job in accepted)
            return list(entries.values())
        else:
            response = client.post(
                f"https://jooble.org/api/{self.key}",
                json={"keywords": self.query, "page": 1},
            )
            result_key = "jobs"
        response.raise_for_status()
        rows = response.json()[result_key]
        if not isinstance(rows, list):
            raise ValueError("Unexpected search feed response")
        return [result for row in rows if isinstance(row, dict) and (result := self.normalize(row))]

    def normalize(self, row: dict, *, early_career_level: bool = False) -> dict | None:
        title = row.get("job_title") or row.get("title")
        job_id = row.get("job_id") or row.get("id") or row.get("linkedin_id")
        url = row.get("job_apply_link") or row.get("apply_url") or row.get("link") or row.get("redirect_url")
        if self.namespace in {"linkedin_job_api", "indeed46"}:
            url = url or row.get("url") or row.get("job_url")
            job_id = job_id or url
            job_id = job_id or url

        third_party = False
        if self.namespace in {"linkedin_job_api", "indeed46"}:
            third_party = True
        if self.namespace == "jsearch":
            primary = url
            choices = [url] if row.get("job_apply_is_direct") is True else []
            options = row.get("apply_options")
            if isinstance(options, list):
                choices.extend(
                    item.get("apply_link") for item in options
                    if isinstance(item, dict) and item.get("is_direct") is True
                )
            url = next((link for link in choices if isinstance(link, str) and valid_url(link, self.hosts)), None)
            if url is None and isinstance(primary, str) and valid_url(primary, self.board_hosts):
                url, third_party = primary, True
        if (
            not isinstance(title, str) or not job_id or not isinstance(url, str)
            or not valid_url(url, self.board_hosts if third_party else self.hosts) or SENIOR.search(title)
            or not (early_career_level or EARLY_CAREER.search(title))
        ):
            return None
        company = row.get("employer_name") or row.get("company") or row.get("company_name") or row.get("organization") or row.get("companyName")
        if isinstance(company, dict):
            company = company.get("display_name")
        if not isinstance(company, str) or not company.strip():
            return None
        location = row.get("job_location") or row.get("location") or row.get("job_location_name")
        if self.namespace == "indeed46" and not re.search(r"\bindia\b", str(location or row.get("jobLocation") or ""), re.I):
            return None
        if self.namespace == "indeed46":
            location = location or row.get("jobLocation")
        if self.namespace == "linkedin_job_api":
            location = row.get("locations_normalized") or row.get("locations") or location
            if isinstance(location, list):
                location = ", ".join(str(part) for part in location if isinstance(part, str))
            countries = row.get("countries_derived") or []
            if not re.search(r"\bindia\b", str(location or ""), re.I) and "India" not in countries:
                return None
            if "India" in countries and not re.search(r"\bindia\b", str(location or ""), re.I):
                location = f"{location}, India" if location else "India"
        if isinstance(location, dict):
            location = location.get("display_name")
        if self.namespace == "jsearch":
            country = str(row.get("job_country") or "").strip()
            if self.country == "in" and country and country.lower() not in {"in", "india"}:
                return None
            if not location:
                location = ", ".join(dict.fromkeys(
                    part.strip() for part in (row.get("job_city"), row.get("job_state"))
                    if isinstance(part, str) and part.strip()
                ))
            if self.country == "in" and country.lower() in {"in", "india"}:
                if not re.search(r"\bindia\b", str(location or ""), re.I):
                    location = f"{location}, India" if location else "India"
        description = normalize_text(str(row.get("job_description") or row.get("description") or row.get("description_text") or row.get("jobDescription") or row.get("snippet") or ""))
        if EXPERIENCED.search(description):
            return None
        kind = "Internship" if re.search(r"\bintern(?:ship)?\b", title, re.I) else "Unspecified"
        if kind == "Unspecified" and str(row.get("job_employment_type") or row.get("contract_time")).lower() in {"fulltime", "full_time", "full-time"}:
            kind = "Full-time"
        now = datetime.now(UTC)
        posted = row.get("job_posted_at_datetime_utc") or row.get("date_posted") or row.get("posted_at") or row.get("created")
        if self.namespace == "linkedin_job_api" and not posted:
            return None
        try:
            posted = datetime.fromisoformat(str(posted).replace("Z", "+00:00"))
            posted = posted.astimezone(UTC).isoformat() if posted.tzinfo else None
        except ValueError:
            posted = None
        if self.namespace == "linkedin_job_api" and (
            not posted or datetime.fromisoformat(posted) < now - timedelta(days=7)
        ):
            return None
        return {
            "id": hashlib.sha256(f"{self.namespace}:{job_id}".encode()).hexdigest(),
            "source": f"{self.namespace}:job-board" if third_party else self.namespace,
            "title": title[:240], "company": company[:160],
            "location": str(location or "Unspecified")[:200], "kind": kind,
            "mode": "Remote" if row.get("job_is_remote") is True else "Unspecified",
            "url": url, "description": description, "posted": posted,
            "verified": now.isoformat(), "deadline": (now + timedelta(days=30)).isoformat(),
            "skills": [skill for skill in SKILLS if re.search(r"(?<!\w)" + re.escape(skill) + r"(?!\w)", description, re.I)],
            "salary": None, "currency": None, "period": None,
            "eligibility": "Early-career title and experience screen. Confirm the employer’s requirements.",
            "category": "Jobs", "active": True, "demo": False,
        }


def configured_search_feeds() -> list[SearchFeed]:
    query = os.getenv("AGGREGATOR_QUERY", "").strip()
    hosts = {host.strip().lower() for host in os.getenv("AGGREGATOR_OFFICIAL_HOSTS", "").split(",") if host.strip()}
    board_hosts = frozenset({
        "www.shine.com", "in.linkedin.com", "www.linkedin.com", "unstop.com",
        "www.glassdoor.co.in", "www.simplyhired.co.in",
    }) if os.getenv("JSEARCH_ALLOW_JOB_BOARDS", "").lower() == "true" else frozenset()
    linkedin_key = os.getenv("LINKEDIN_JOB_API_KEY", "").strip()
    indeed_key = os.getenv("INDEED_API_KEY", "").strip()
    if not hosts and not board_hosts and not linkedin_key and not indeed_key:
        return []
    country = os.getenv("AGGREGATOR_COUNTRY", "in").lower()
    if not re.fullmatch(r"[a-z]{2}", country):
        raise ValueError("AGGREGATOR_COUNTRY must be a two-letter country code")
    feeds = []
    for name in ("adzuna", "jsearch", "jooble"):
        key = os.getenv(f"{name.upper()}_API_KEY", "").strip()
        app_id = os.getenv("ADZUNA_APP_ID", "").strip() if name == "adzuna" else ""
        source_query = query
        if name == "jsearch":
            overrides = os.getenv("JSEARCH_QUERIES", "")
            if overrides:
                source_query = "\n".join(dict.fromkeys(line.strip() for line in overrides.splitlines() if line.strip()))
                if len(source_query.splitlines()) > 6:
                    raise ValueError("Set at most six JSEARCH_QUERIES")
            elif not source_query and country == "in":
                source_query = "fresher jobs in India\ngraduate trainee jobs in India\ninternships in India"
        allowed_boards = board_hosts if name == "jsearch" else frozenset()
        if key and source_query and (hosts or allowed_boards) and (name != "adzuna" or app_id):
            if name == "jooble" and not re.fullmatch(r"[A-Za-z0-9_-]+", key):
                raise ValueError("Invalid JOOBLE_API_KEY format")
            feeds.append(SearchFeed(name, source_query, key, hosts, app_id, country, board_hosts=allowed_boards))
    if indeed_key:
        feeds.append(SearchFeed(
            "indeed46", "", indeed_key, hosts, country=country,
            board_hosts=frozenset({"www.indeed.com", "in.indeed.com", "indeed.com"}),
        ))
    if linkedin_key:
        feeds.append(SearchFeed(
            "linkedin_job_api", "", linkedin_key, hosts, country=country,
            board_hosts=frozenset({"www.linkedin.com", "in.linkedin.com", "linkedin.com"}),
        ))
    return feeds


@dataclass
class JobicyFeed:
    geo: str = ""
    namespace: str = "jobicy"
    snapshot: bool = False

    def fetch(self, client: httpx.Client) -> list[dict]:
        entries = {}
        cursor = None
        seen = set()
        for _ in range(20):
            params = {"count": "100", "level": "entry-level,junior"}
            if self.geo:
                params["geo"] = self.geo
            if cursor:
                params["cursor"] = cursor
            request = client.get("https://jobicy.com/api/jobs", params=params)
            request.raise_for_status()
            payload = request.json()
            if payload.get("success") is False or not isinstance(payload.get("jobs"), list):
                raise ValueError("Unexpected Jobicy response")
            for item in payload["jobs"]:
                if isinstance(item, dict) and (row := self.normalize(item)):
                    entries[row["id"]] = row
            cursor = payload.get("nextCursor")
            if not cursor:
                break
            if not isinstance(cursor, str) or cursor in seen:
                raise ValueError("Unexpected Jobicy pagination")
            seen.add(cursor)
        return list(entries.values())

    def normalize(self, row: dict) -> dict | None:
        title = row.get("jobTitle")
        level = str(row.get("jobLevel") or "")
        if not isinstance(title, str) or SENIOR.search(title):
            return None
        url = row.get("url")
        if not isinstance(url, str) or not valid_url(url, {"jobicy.com"}) or not urlsplit(url).path.startswith("/jobs/"):
            return None
        feed = SearchFeed(self.namespace, "", "", {"jobicy.com"})
        listing = feed.normalize({
            "id": row.get("id"), "title": title,
            "company": row.get("companyName"), "location": row.get("jobGeo"), "link": url,
            "description": row.get("jobDescription"), "created": row.get("pubDate"), "job_is_remote": True,
            "contract_time": "full-time" if "full-time" in (row.get("jobTypeSlugs") or []) else "",
        }, early_career_level=bool(EARLY_CAREER.search(level)))
        if listing is None:
            return None
        listing["eligibility"] = "Early-career title or provider level. Confirm requirements and eligible locations on Jobicy."
        listing["deadline"] = None
        expiry = row.get("expiryDate")
        if expiry:
            try:
                date = datetime.fromisoformat(str(expiry).replace("Z", "+00:00"))
                if date.tzinfo and date <= datetime.now(UTC):
                    return None
                if date.tzinfo:
                    listing["deadline"] = date.astimezone(UTC).isoformat()
            except ValueError:
                pass
        return listing
