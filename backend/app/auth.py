import os
import re
import secrets
import time
from collections import defaultdict
from functools import lru_cache
from threading import Lock
from urllib.parse import urlsplit

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db import DEMO

bearer = HTTPBearer(auto_error=False)
usage: dict[str, tuple[int, int]] = defaultdict(lambda: (0, 0))
lock = Lock()


@lru_cache
def keys(issuer: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(f"{issuer}/.well-known/jwks.json", timeout=5)


def claims_for(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    if credentials is None:
        raise HTTPException(401, "Sign in to continue")
    token = credentials.credentials
    issuer = os.getenv("SUPABASE_URL", "").rstrip("/") + "/auth/v1"
    if DEMO and token.startswith("demo."):
        secret = os.getenv("DEMO_SECRET", "")
        if secret and secrets.compare_digest(token[5:], secret):
            return {"sub": "preview"}
        raise HTTPException(401, "Invalid demo session")
    if urlsplit(issuer).scheme != "https" or len(token) > 8192:
        raise HTTPException(401, "Authentication unavailable")
    try:
        header = jwt.get_unverified_header(token)
        if header.get("alg") not in ("RS256", "ES256"):
            raise ValueError("Unsupported signing algorithm")
        claims = jwt.decode(
            token, keys(issuer).get_signing_key_from_jwt(token).key,
            algorithms=["RS256", "ES256"], audience="authenticated", issuer=issuer,
            options={"require": ["exp", "sub", "iss", "aud"]},
        )
        if claims.get("role") != "authenticated" or not re.fullmatch(
            r"[a-fA-F0-9-]{36}", claims["sub"],
        ):
            raise ValueError("Invalid user claims")
        methods = {entry.get("method") for entry in claims.get("amr", []) if isinstance(entry, dict)}
        if claims.get("aal") != "aal2" or "oauth" not in methods or methods.isdisjoint({"totp", "mfa/totp"}) or (
            "google" not in claims.get("app_metadata", {}).get("providers", [])
        ):
            raise HTTPException(403, "Sign in with Google and verify your authenticator code")
        return claims
    except (jwt.PyJWTError, ValueError, TypeError) as exc:
        raise HTTPException(401, "Invalid session") from exc


def identity(claims: dict = Depends(claims_for)) -> str:
    return claims["sub"]


def rate_limit(request: Request) -> None:
    key = request.client.host if request.client else "unknown"
    minute = int(time.monotonic() // 60)
    with lock:
        previous, count = usage[key]
        if len(usage) > 4096:
            for expired in [ip for ip, (window, _) in usage.items() if window < minute]:
                usage.pop(expired, None)
        if previous == minute and count >= 600:
            raise HTTPException(429, "Try again in a minute")
        usage[key] = (minute, count + 1 if previous == minute else 1)


def verified_email(claims: dict) -> str:
    email = claims.get("email") or ""
    if not isinstance(email, str) or len(email) > 254 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", email,
    ):
        raise HTTPException(422, "Sign in with a verified email account")
    return email
