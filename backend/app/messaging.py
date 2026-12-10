import hashlib
import hmac
import os
import re
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from urllib.parse import quote

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import identity
from app.db import DEMO, Job, MessageSubscription, session

Channel = Literal["telegram", "whatsapp"]
Db = Annotated[Session, Depends(session)]
Subject = Annotated[str, Depends(identity)]
router = APIRouter(prefix="/api/v1")
TOKEN = re.compile(r"[A-Za-z0-9_-]{32}")


def enabled(channel: str) -> bool:
    if DEMO:
        return False
    if channel == "telegram":
        username = os.getenv("TELEGRAM_BOT_USERNAME", "")
        return bool(re.fullmatch(r"[A-Za-z0-9_]{5,32}", username) and os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_WEBHOOK_SECRET"))
    return all(os.getenv(key) for key in (
        "WHATSAPP_TOKEN", "WHATSAPP_PHONE_ID", "WHATSAPP_APP_SECRET", "WHATSAPP_VERIFY_TOKEN", "WHATSAPP_DIGEST_TEMPLATE",
    )) and bool(re.fullmatch(r"[1-9]\d{6,14}", os.getenv("WHATSAPP_CONTACT_NUMBER", "")))


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


@router.get("/message-alerts")
def list_message_alerts(db: Db, subject: Subject):
    rows = {row.channel: row for row in db.scalars(select(MessageSubscription).where(MessageSubscription.subject == subject))}
    return [{
        "channel": name, "available": enabled(name),
        "connected": bool(rows.get(name) and rows[name].destination),
    } for name in ("telegram", "whatsapp")]


@router.post("/message-alerts/{channel}/link")
def link_channel(channel: Channel, db: Db, subject: Subject):
    if not enabled(channel):
        raise HTTPException(503, "This messaging channel is unavailable")
    row = db.get(MessageSubscription, (subject, channel))
    if row and row.destination:
        raise HTTPException(409, "Disconnect this channel before linking another account")
    now = datetime.now(UTC)
    if row is None:
        row = MessageSubscription(subject=subject, channel=channel, since=now.isoformat())
        db.add(row)
    token = secrets.token_urlsafe(24)
    row.challenge = digest(token)
    row.expires = (now + timedelta(minutes=10)).isoformat()
    try:
        db.commit()
    except IntegrityError as exc:
        raise HTTPException(409, "Link request changed. Try again.") from exc
    if channel == "telegram":
        url = f"https://t.me/{os.environ['TELEGRAM_BOT_USERNAME']}?start={token}"
    else:
        url = f"https://wa.me/{os.environ['WHATSAPP_CONTACT_NUMBER']}?text={quote(f'LINK {token}')}"
    return {"url": url}


@router.delete("/message-alerts/{channel}", status_code=204)
def disconnect(channel: Channel, db: Db, subject: Subject):
    row = db.get(MessageSubscription, (subject, channel))
    if row:
        db.delete(row)
        db.commit()


def receive(db: Session, channel: Channel, sender: str, text: str) -> bool:
    if not re.fullmatch(r"[1-9]\d{0,19}", sender):
        return False
    command, _, value = text.strip().partition(" ")
    if command.lower() in {"stop", "/stop"}:
        row = db.scalar(select(MessageSubscription).where(
            MessageSubscription.channel == channel, MessageSubscription.destination == sender,
        ).with_for_update())
        if row:
            db.delete(row)
            db.commit()
        return False
    if command.lower() != ("/start" if channel == "telegram" else "link") or not TOKEN.fullmatch(value):
        return False
    now = datetime.now(UTC).isoformat()
    row = db.scalar(select(MessageSubscription).where(
        MessageSubscription.channel == channel, MessageSubscription.challenge == digest(value),
        MessageSubscription.expires > now, MessageSubscription.destination.is_(None),
    ).with_for_update())
    if row:
        row.destination, row.challenge, row.expires, row.since = sender, None, None, now
        try:
            db.commit()
            return True
        except IntegrityError:
            db.rollback()
    return False


@router.post("/webhooks/telegram")
async def telegram_webhook(request: Request, db: Db):
    expected = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
    supplied = request.headers.get("x-telegram-bot-api-secret-token", "")
    if not enabled("telegram") or not expected or not hmac.compare_digest(expected, supplied):
        raise HTTPException(403, "Invalid webhook")
    payload = await request.json()
    message = payload.get("message", {})
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    if not isinstance(chat_id, int) or chat.get("type") != "private" or chat_id != message.get("from", {}).get("id"):
        return {"ok": True}
    text = str(message.get("text", "")).strip()
    command, _, value = text.partition(" ")
    linked = receive(db, "telegram", str(chat_id), text)
    if command.lower() == "/start":
        if linked:
            reply = "Telegram is linked to FresherFlow. Return to the app and select Check connection."
        elif not value:
            reply = "Open FresherFlow → Alerts → Telegram and send the full linking command shown there."
        else:
            reply = "This linking command could not be used. Check your connection in FresherFlow or generate a new link."
        return {"method": "sendMessage", "chat_id": chat_id, "text": reply}
    return {"ok": True}


@router.get("/webhooks/whatsapp")
def whatsapp_handshake(request: Request):
    params = request.query_params
    expected = os.getenv("WHATSAPP_VERIFY_TOKEN", "")
    if not enabled("whatsapp") or params.get("hub.mode") != "subscribe" or not hmac.compare_digest(
        expected, params.get("hub.verify_token", ""),
    ):
        raise HTTPException(403, "Invalid webhook")
    challenge = params.get("hub.challenge", "")
    if not challenge.isdigit():
        raise HTTPException(400, "Invalid challenge")
    return PlainTextResponse(challenge)


@router.post("/webhooks/whatsapp")
async def whatsapp_webhook(request: Request, db: Db):
    if not enabled("whatsapp"):
        raise HTTPException(403, "Invalid webhook")
    body = await request.body()
    signature = "sha256=" + hmac.new(os.environ["WHATSAPP_APP_SECRET"].encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, request.headers.get("x-hub-signature-256", "")):
        raise HTTPException(403, "Invalid webhook")
    payload = await request.json()
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            if value.get("metadata", {}).get("phone_number_id") != os.getenv("WHATSAPP_PHONE_ID"):
                continue
            for message in value.get("messages", []):
                receive(db, "whatsapp", message.get("from", ""), message.get("text", {}).get("body", ""))
    return {"ok": True}


def deliver_message(client: httpx.Client, subscription: MessageSubscription, jobs: list[Job]) -> None:
    if subscription.channel == "telegram":
        lines = [f"{job.title} · {job.company}\n{job.url}" for job in jobs[:5]]
        response = client.post(
            f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage",
            json={"chat_id": subscription.destination, "text": "New FresherFlow matches\n\n" + "\n\n".join(lines)[:3800]},
        )
    else:
        job = jobs[0]
        detail = " ".join(f"{job.title} · {job.company}".split())[:400]
        response = client.post(
            f"https://graph.facebook.com/v25.0/{os.environ['WHATSAPP_PHONE_ID']}/messages",
            headers={"Authorization": f"Bearer {os.environ['WHATSAPP_TOKEN']}"},
            json={
                "messaging_product": "whatsapp", "to": subscription.destination, "type": "template",
                "template": {
                    "name": os.environ["WHATSAPP_DIGEST_TEMPLATE"],
                    "language": {"code": os.getenv("WHATSAPP_TEMPLATE_LANGUAGE", "en")},
                    "components": [{"type": "body", "parameters": [
                        {"type": "text", "text": detail},
                        {"type": "text", "text": job.url},
                    ]}],
                },
            },
        )
    response.raise_for_status()
    if subscription.channel == "telegram" and not response.json().get("ok"):
        raise ValueError("Telegram did not accept the digest")
