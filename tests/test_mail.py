from unittest.mock import MagicMock

import httpx

from app.mail import send_email


def test_smtp_starts_tls_before_authenticating(monkeypatch):
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    for name, value in {
        "ALERT_FROM": "alerts@example.org", "SMTP_HOST": "mail.example.org",
        "SMTP_PORT": "587", "SMTP_USERNAME": "user", "SMTP_PASSWORD": "test", "SMTP_TLS_MODE": "starttls",
    }.items():
        monkeypatch.setenv(name, value)
    smtp = MagicMock()
    monkeypatch.setattr("app.mail.smtplib.SMTP", smtp)
    with httpx.Client() as client:
        send_email(client, "recipient@example.org", "Body", "digest-id")
    session = smtp.return_value.__enter__.return_value
    assert [call[0] for call in session.method_calls] == ["starttls", "login", "send_message"]
    assert session.send_message.call_args.args[0]["To"] == "recipient@example.org"
