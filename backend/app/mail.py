import os
import smtplib
import ssl
from email.message import EmailMessage

import httpx


def email_transport() -> str | None:
    if not os.getenv("ALERT_FROM"):
        return None
    if os.getenv("RESEND_API_KEY"):
        return "resend"
    if os.getenv("SMTP_HOST"):
        return "smtp"
    return None


def send_email(client: httpx.Client, recipient: str, body: str, identifier: str) -> None:
    sender = os.environ["ALERT_FROM"]
    title = "New FresherFlow job matches"
    transport = email_transport()
    if transport == "resend":
        response = client.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {os.environ['RESEND_API_KEY']}", "Idempotency-Key": identifier},
            json={"from": sender, "to": [recipient], "subject": title, "text": body},
        )
        response.raise_for_status()
    elif transport == "smtp":
        email = EmailMessage()
        email["From"] = sender
        email["To"] = recipient
        email["Subject"] = title
        email["Message-ID"] = f"<{identifier}@fresherflow.invalid>"
        email.set_content(body)
        tls = ssl.create_default_context()
        host = os.environ["SMTP_HOST"]
        mode = os.getenv("SMTP_TLS_MODE", "starttls")
        port = int(os.getenv("SMTP_PORT") or (465 if mode == "implicit" else 587))
        if mode == "implicit":
            connection = smtplib.SMTP_SSL(host, port, timeout=12, context=tls)
        elif mode == "starttls":
            connection = smtplib.SMTP(host, port, timeout=12)
        else:
            raise ValueError("SMTP_TLS_MODE must be implicit or starttls")
        with connection as session:
            if mode == "starttls":
                session.starttls(context=tls)
            if username := os.getenv("SMTP_USERNAME"):
                session.login(username, os.environ["SMTP_PASSWORD"])
            session.send_message(email)
    else:
        raise ValueError("Email delivery is not configured")
