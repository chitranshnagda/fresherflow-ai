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
