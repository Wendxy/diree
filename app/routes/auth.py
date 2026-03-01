from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse

from app.auth import (
    build_google_auth_redirect,
    clear_session,
    establish_session,
    exchange_google_code,
    verify_google_id_token,
)
from app.config import Settings, get_settings

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/google/start")
def google_start(request: Request, settings: Settings = Depends(get_settings)):
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(status_code=501, detail="Google OAuth is not configured")

    state = secrets.token_urlsafe(24)
    request.session["oauth_state"] = state
    return RedirectResponse(url=build_google_auth_redirect(settings, state), status_code=302)


@router.get("/google/callback")
def google_callback(
    request: Request,
    code: str,
    state: str,
    settings: Settings = Depends(get_settings),
):
    expected_state = request.session.get("oauth_state")
    if not expected_state or state != expected_state:
        raise HTTPException(status_code=400, detail="Invalid OAuth state")

    token_payload = exchange_google_code(settings, code)
    claims = verify_google_id_token(settings, token_payload.get("id_token", ""))
    email = claims.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="Google account email not available")

    if settings.allowed_user_email and email != settings.allowed_user_email:
        raise HTTPException(status_code=403, detail="User not allowed")

    establish_session(request, email=email, access_token=token_payload.get("access_token"))
    return RedirectResponse(url="/dashboard", status_code=302)


@router.post("/logout")
def logout(request: Request):
    clear_session(request)
    return JSONResponse({"status": "ok", "message": "logged out"})
