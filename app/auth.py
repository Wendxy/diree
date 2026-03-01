from __future__ import annotations

from datetime import datetime, timedelta
from urllib.parse import urlencode

import requests
from fastapi import HTTPException, Request, status
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from app.config import Settings


GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"


def build_google_auth_redirect(settings: Settings, state: str) -> str:
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_oauth_redirect_uri,
        "response_type": "code",
        "scope": "openid email profile https://www.googleapis.com/auth/calendar.readonly https://www.googleapis.com/auth/gmail.readonly",
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def exchange_google_code(settings: Settings, code: str) -> dict:
    payload = {
        "code": code,
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "redirect_uri": settings.google_oauth_redirect_uri,
        "grant_type": "authorization_code",
    }
    resp = requests.post(GOOGLE_TOKEN_URL, data=payload, timeout=20)
    if resp.status_code >= 400:
        raise HTTPException(status_code=400, detail="Unable to exchange Google auth code")
    return resp.json()


def verify_google_id_token(settings: Settings, token: str) -> dict:
    request = google_requests.Request()
    try:
        return id_token.verify_oauth2_token(token, request, settings.google_client_id)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Invalid Google identity token") from exc


def establish_session(request: Request, email: str, access_token: str | None = None) -> None:
    request.session["user_email"] = email
    request.session["authenticated_at"] = datetime.utcnow().isoformat()
    request.session["session_expires_at"] = (datetime.utcnow() + timedelta(days=7)).isoformat()
    if access_token:
        request.session["google_access_token"] = access_token


def clear_session(request: Request) -> None:
    request.session.clear()


def require_auth_user(request: Request, settings: Settings) -> str:
    if settings.dev_auth_email:
        establish_session(request, settings.dev_auth_email)
        return settings.dev_auth_email

    email = request.session.get("user_email")
    if not email:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    if settings.allowed_user_email and email != settings.allowed_user_email:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not allowed")

    return email
