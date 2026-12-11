import pytest
from fastapi.testclient import TestClient

from app.db import Base
from app.main import app, engine

HEADERS = {"Authorization": "Bearer demo.test-secret"}


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app) as client:
        yield client


def test_jobs_require_auth_and_filter_sample_listings(client):
    assert client.get("/api/v1/jobs").status_code == 401
    result = client.get("/api/v1/jobs", params={"kind": "Internship", "mode": "Remote"}, headers=HEADERS)
    assert result.status_code == 200
    jobs = result.json()
    assert len(jobs) == 2
    assert all(job["demo"] and not job["url"] and job["kind"] == "Internship" for job in jobs)


def test_profile_matching_and_optimistic_revision(client):
    initial = client.get("/api/v1/workspace", headers=HEADERS).json()
    state = initial["data"]
    state["profile"]["skills"] = ["Python", "SQL", "Git"]
    state["profile"]["locations"] = ["Bengaluru"]
    state["profile"]["interests"] = ["Full-time"]
    state["saved"] = ["demo-0"]
    result = client.put("/api/v1/workspace", json=state, headers={**HEADERS, "If-Match": "0"})
    assert result.status_code == 200
    assert result.json()["revision"] == 1
    assert client.put("/api/v1/workspace", json=state, headers={**HEADERS, "If-Match": "0"}).status_code == 409
    assert client.get("/api/v1/workspace", headers=HEADERS).json()["data"]["saved"] == ["demo-0"]
    job = client.get("/api/v1/jobs/demo-0", headers=HEADERS).json()
    assert job["match"]["score"] == 100
    assert job["match"]["missing"] == []
    assert client.delete("/api/v1/workspace", headers=HEADERS).status_code == 204
    assert client.get("/api/v1/workspace", headers=HEADERS).json()["revision"] == 0


def test_recommended_pay_requires_sourced_matching_period(client):
    state = client.get("/api/v1/workspace", headers=HEADERS).json()["data"]
    state["profile"]["skills"] = ["Python", "SQL", "Git"]
    state["profile"]["annual_ctc"] = 400000
    assert client.put("/api/v1/workspace", json=state, headers={**HEADERS, "If-Match": "0"}).status_code == 200
    result = client.get("/api/v1/jobs", params={"kind": "Full-time", "recommended": True}, headers=HEADERS)
    assert result.json() == []


def test_risk_check_is_local_and_rejects_invalid_urls(client):
    response = client.post("/api/v1/link-risk", json={"url": "http://bit.ly/test"}, headers=HEADERS)
    assert response.status_code == 200
    assert len(response.json()["flags"]) == 2
    assert client.post("/api/v1/link-risk", json={"url": "file:///etc/passwd"}, headers=HEADERS).status_code == 422


def test_ai_missing_provider_is_explicit(client, monkeypatch):
    monkeypatch.delenv("AI_PROVIDER", raising=False)
    response = client.post("/api/v1/ai", json={"action": "career"}, headers=HEADERS)
    assert response.status_code == 503
    assert "unavailable" in response.json()["detail"]


def test_insights_does_not_invent_salary(client):
    result = client.get("/api/v1/insights", headers=HEADERS).json()
    assert result["total"] == 6
    assert not result["compensation"]
    assert any(item["skill"] == "Python" and item["count"] == 3 for item in result["skills"])


def test_workspace_isolation(client):
    from app.auth import identity

    app.dependency_overrides[identity] = lambda: "alice"
    try:
        state = client.get("/api/v1/workspace").json()["data"]
        state["profile"]["name"] = "Alice"
        assert client.put("/api/v1/workspace", json=state, headers={"If-Match": "0"}).status_code == 200
        app.dependency_overrides[identity] = lambda: "bob"
        assert client.get("/api/v1/workspace").json()["data"]["profile"]["name"] == ""
    finally:
        app.dependency_overrides.pop(identity)


def test_demo_alerts_cannot_send(client):
    result = client.get("/api/v1/alerts", headers=HEADERS)
    assert result.json() == {"cadence": "off", "available": False}
    assert client.put("/api/v1/alerts", headers=HEADERS, json={"cadence": "daily"}).status_code == 503
    assert client.put("/api/v1/alerts", headers=HEADERS, json={"cadence": "off"}).status_code == 200


def test_payload_size_is_bounded(client):
    assert client.post("/api/v1/ai", headers=HEADERS, content="x" * 256_001).status_code == 413


def test_resume_analysis_and_semantic_requirements(client):
    result = client.post("/api/v1/resume/analyze", headers=HEADERS, json={"text": "Skills:\nPython, Git, SQL"})
    assert result.json() == {"skills": ["Python", "SQL", "Git"], "headings": ["Skills"]}
    assert client.post("/api/v1/semantic-search", headers=HEADERS, json={"query": "software"}).status_code == 503


def test_admin_requires_server_managed_role_and_mfa(client):
    from app.auth import claims_for

    app.dependency_overrides[claims_for] = lambda: {"sub": "x", "app_metadata": {"role": "admin"}, "aal": "aal1"}
    try:
        assert client.get("/api/v1/admin/status").status_code == 403
        app.dependency_overrides[claims_for] = lambda: {"sub": "x", "app_metadata": {"role": "admin"}, "aal": "aal2"}
        assert client.get("/api/v1/admin/status").json()["database"] == "ok"
    finally:
        app.dependency_overrides.pop(claims_for)


def test_signed_auth_checks_audience_issuer_and_expiry(client, monkeypatch):
    from datetime import UTC, datetime, timedelta
    from types import SimpleNamespace

    import jwt
    from cryptography.hazmat.primitives.asymmetric import ec

    from app import auth

    private = ec.generate_private_key(ec.SECP256R1())
    issuer = "https://auth.example.invalid/auth/v1"
    monkeypatch.setenv("SUPABASE_URL", "https://auth.example.invalid")
    monkeypatch.setattr(auth, "is_existing_account", lambda _: False)
    monkeypatch.setattr(auth, "keys", lambda _: SimpleNamespace(
        get_signing_key_from_jwt=lambda _: SimpleNamespace(key=private.public_key()),
    ))
    now = datetime.now(UTC)
    claims = {
        "sub": "12345678-90ab-4def-a987-123456789abc",
        "role": "authenticated", "iss": issuer, "aud": "authenticated",
        "aal": "aal2", "amr": [{"method": "oauth"}, {"method": "mfa/totp"}],
        "app_metadata": {"providers": ["google"]},
        "exp": now + timedelta(minutes=1),
    }

    def get(**overrides):
        token = jwt.encode({**claims, **overrides}, private, algorithm="ES256")
        return client.get("/api/v1/workspace", headers={"Authorization": f"Bearer {token}"})

    assert get().status_code == 200
    assert get(aal="aal1").status_code == 403
    monkeypatch.setattr(auth, "is_existing_account", lambda _: True)
    assert get(aal="aal1").status_code == 200
    monkeypatch.setattr(auth, "is_existing_account", lambda _: False)
    assert get(amr=[{"method": "otp"}, {"method": "mfa/totp"}]).status_code == 403
    assert get(aud="other").status_code == 401
    assert get(iss="https://other.example.invalid").status_code == 401
    assert get(exp=now - timedelta(seconds=1)).status_code == 401


def test_health_distinguishes_database_connection_from_schema(client):
    assert client.get("/api/v1/health").json()["schema"] == "ready"
    Base.metadata.tables["workspaces"].drop(engine)
    assert client.get("/api/v1/health").json()["schema"] == "incomplete"
    Base.metadata.drop_all(engine)
    result = client.get("/api/v1/health").json()
    assert result["status"] == "ok"
    assert result["schema"] == "missing"


def test_signed_in_user_can_save_cadence_without_a_mail_sender(client, monkeypatch):
    from app import main
    from app.auth import claims_for

    monkeypatch.setattr(main, "DEMO", False)
    monkeypatch.setattr(main, "email_transport", lambda: None)
    monkeypatch.setitem(app.dependency_overrides, claims_for, lambda: {
        "sub": "test-user", "email": "reader@example.org",
    })

    saved = client.put("/api/v1/alerts", json={"cadence": "daily"})
    assert saved.status_code == 200
    assert saved.json() == {"cadence": "daily", "available": False}
    assert client.get("/api/v1/alerts").json() == saved.json()
