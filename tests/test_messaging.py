from urllib.parse import parse_qs, urlsplit

from fastapi.testclient import TestClient

from app import main, messaging
from app.db import Base


def test_telegram_requires_valid_webhook_and_consumes_link_once(monkeypatch):
    monkeypatch.setattr(messaging, "DEMO", False)
    monkeypatch.setenv("TELEGRAM_BOT_USERNAME", "example_bot")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "test-webhook-secret")
    auth = {"Authorization": "Bearer demo.test-secret"}
    Base.metadata.drop_all(main.engine)
    with TestClient(main.app) as client:
        result = client.post("/api/v1/message-alerts/telegram/link", headers=auth)
        assert result.status_code == 200
        value = parse_qs(urlsplit(result.json()["url"]).query)["start"][0]
        hook = "/api/v1/webhooks/telegram"
        payload = {"message": {"chat": {"type": "private", "id": 123}, "from": {"id": 123}, "text": f"/start {value}"}}
        assert client.post(hook, json=payload).status_code == 403
        headers = {"X-Telegram-Bot-Api-Secret-Token": "test-webhook-secret"}
        start = {**payload, "message": {**payload["message"], "text": "/start"}}
        help_reply = client.post(hook, headers=headers, json=start).json()
        assert help_reply["method"] == "sendMessage"
        assert "full linking command" in help_reply["text"]
        linked = client.post(hook, headers=headers, json=payload)
        assert linked.status_code == 200
        assert linked.json()["chat_id"] == 123
        assert "Telegram is linked" in linked.json()["text"]
        assert client.get("/api/v1/message-alerts", headers=auth).json()[0]["connected"]
        assert client.delete("/api/v1/message-alerts/telegram", headers=auth).status_code == 204
        assert client.post(hook, headers=headers, json=payload).status_code == 200
        assert not client.get("/api/v1/message-alerts", headers=auth).json()[0]["connected"]


def test_whatsapp_requires_signed_payload_and_the_configured_sender(monkeypatch):
    import hashlib
    import hmac
    import json

    monkeypatch.setattr(messaging, "DEMO", False)
    for key, value in {
        "WHATSAPP_TOKEN": "test-token", "WHATSAPP_PHONE_ID": "42",
        "WHATSAPP_APP_SECRET": "app-secret", "WHATSAPP_VERIFY_TOKEN": "verify-token",
        "WHATSAPP_DIGEST_TEMPLATE": "jobs", "WHATSAPP_CONTACT_NUMBER": "919999999999",
    }.items():
        monkeypatch.setenv(key, value)
    auth = {"Authorization": "Bearer demo.test-secret"}
    Base.metadata.drop_all(main.engine)
    with TestClient(main.app) as client:
        hook = "/api/v1/webhooks/whatsapp"
        assert client.get(hook, params={
            "hub.mode": "subscribe", "hub.verify_token": "verify-token", "hub.challenge": "12345",
        }).text == "12345"
        result = client.post("/api/v1/message-alerts/whatsapp/link", headers=auth)
        command = parse_qs(urlsplit(result.json()["url"]).query)["text"][0]

        def deliver(phone_id, sign=True):
            body = json.dumps({"entry": [{"changes": [{"value": {
                "metadata": {"phone_number_id": phone_id},
                "messages": [{"from": "919999999998", "text": {"body": command}}],
            }}]}]}).encode()
            signature = hmac.new(b"app-secret", body, hashlib.sha256).hexdigest()
            headers = {"X-Hub-Signature-256": "sha256=" + signature} if sign else {}
            return client.post(hook, content=body, headers=headers)

        assert deliver("42", sign=False).status_code == 403
        assert deliver("different").status_code == 200
        assert not client.get("/api/v1/message-alerts", headers=auth).json()[1]["connected"]
        assert deliver("42").status_code == 200
        assert client.get("/api/v1/message-alerts", headers=auth).json()[1]["connected"]
