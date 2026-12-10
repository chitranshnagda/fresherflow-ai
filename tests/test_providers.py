from app.providers import Board


def test_lever_requires_official_board_link_and_early_career_title():
    adapter = Board("lever", "authorized-board")
    row = {
        "id": "provider-id",
        "text": "Data Intern",
        "applyUrl": "https://jobs.lever.co/authorized-board/provider-id/apply",
        "descriptionPlain": "Learn SQL and Python",
        "workplaceType": "remote",
        "createdAt": 1700000000000,
    }
    result = adapter.normalize(row)
    assert result
    assert result["kind"] == "Internship"
    assert result["mode"] == "Remote"
    assert result["skills"] == ["Python", "SQL"]
    assert result["posted"] != result["verified"]
    assert result["salary"] is None
    assert adapter.normalize({**row, "applyUrl": "https://example.org/apply"}) is None
    assert adapter.normalize({**row, "text": "Senior Data Intern"}) is None
    assert adapter.normalize({**row, "descriptionPlain": "Requires 3 years of experience"}) is None


def test_search_feed_only_accepts_direct_approved_early_career_postings():
    from app.providers import SearchFeed

    feed = SearchFeed("jsearch", "intern", "test", {"careers.example.org"})
    row = {
        "job_id": "test", "job_title": "Data Intern", "employer_name": "Example",
        "job_apply_link": "https://careers.example.org/roles/1", "job_apply_is_direct": True,
        "job_description": "Learn Python",
    }
    result = feed.normalize(row)
    assert result and result["kind"] == "Internship"
    assert result["skills"] == ["Python"]
    assert result["deadline"] > result["verified"]
    assert not feed.snapshot
    assert feed.normalize({**row, "job_apply_is_direct": False}) is None
    assert feed.normalize({**row, "job_apply_link": "https://other.example.org/roles/1"}) is None


def test_jobicy_preserves_attribution_link_and_original_title():
    from app.providers import JobicyFeed

    row = {
        "id": 23, "jobTitle": "Software Engineer", "jobLevel": "Entry-Level",
        "companyName": "Example Co", "jobGeo": "Worldwide",
        "jobDescription": "Learn Python", "url": "https://jobicy.com/jobs/23-software-engineer",
        "jobTypeSlugs": ["full-time"],
    }
    job = JobicyFeed().normalize(row)
    assert job and job["title"] == row["jobTitle"]
    assert job["source"] == "jobicy" and job["url"] == row["url"]
    assert job["mode"] == "Remote"
    assert JobicyFeed().normalize({**row, "jobLevel": "Senior"}) is None
    assert JobicyFeed().normalize({**row, "url": "https://other.example/jobs/23"}) is None


def test_jsearch_india_labels_only_confirmed_country_and_keeps_remote():
    from app.providers import SearchFeed

    feed = SearchFeed("jsearch", "internship in India", "test", {"careers.example.org"}, country="in")
    row = {
        "job_id": "ind-1", "job_title": "Data Intern", "employer_name": "Example",
        "job_apply_link": "https://careers.example.org/roles/1", "job_apply_is_direct": True,
        "job_city": "Pune", "job_state": "Maharashtra", "job_country": "IN", "job_is_remote": True,
    }
    result = feed.normalize(row)
    assert result and result["location"] == "Pune, Maharashtra, India"
    assert result["mode"] == "Remote"
    assert feed.normalize({**row, "job_country": "US"}) is None


def test_search_feed_logs_status_without_logging_secret(caplog):
    import httpx
    import pytest

    from app.providers import SearchFeed

    def forbidden(request):
        assert request.url.path == "/search-v2"
        return httpx.Response(403, text="private provider response")

    feed = SearchFeed("jsearch", "fresher", "private-api-key", {"careers.example.org"})
    with httpx.Client(transport=httpx.MockTransport(forbidden)) as client:
        with pytest.raises(httpx.RequestError, match="HTTP 403"):
            feed.fetch(client)
    assert "subscription" in caplog.text
    assert "private-api-key" not in caplog.text
    assert "private provider response" not in caplog.text


def test_jsearch_can_use_an_approved_direct_alternative():
    from app.providers import SearchFeed

    feed = SearchFeed("jsearch", "internships in India", "test", {"jobs.lever.co"})
    job = {
        "job_id": "alt", "job_title": "Data Intern", "employer_name": "Example",
        "job_apply_link": "https://aggregator.example/listing", "job_country": "IN",
        "apply_options": [
            {"apply_link": "https://other.example/job", "is_direct": True},
            {"apply_link": "https://jobs.lever.co/example/job", "is_direct": True},
        ],
    }
    assert feed.normalize(job)["url"] == "https://jobs.lever.co/example/job"
    job["apply_options"][1]["is_direct"] = False
    assert feed.normalize(job) is None


def test_jsearch_board_fallback_is_labeled_and_restricted():
    from app.providers import SearchFeed

    feed = SearchFeed("jsearch", "intern", "test", set(), board_hosts=frozenset({"www.shine.com"}))
    row = {
        "job_id": "board-1", "job_title": "Data Intern", "employer_name": "Example",
        "job_apply_link": "https://www.shine.com/jobs/example", "job_country": "IN",
    }
    result = feed.normalize(row)
    assert result and result["source"] == "jsearch:job-board"
    assert feed.normalize({**row, "job_apply_link": "https://www.shine.com.example/jobs/example"}) is None
    assert feed.normalize({**row, "job_country": "US"}) is None
