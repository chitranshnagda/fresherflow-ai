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
