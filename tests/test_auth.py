from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.auth import require_auth_user
from app.config import Settings


def test_only_configured_user_is_allowed() -> None:
    req = SimpleNamespace(session={"user_email": "blocked@example.com"})
    settings = Settings(
        allowed_user_email="tester@example.com",
        app_secret_key="x",
        app_env="test",
        firestore_use_emulator=True,
    )

    with pytest.raises(HTTPException):
        require_auth_user(req, settings)


def test_allowed_user_passes() -> None:
    req = SimpleNamespace(session={"user_email": "tester@example.com"})
    settings = Settings(
        allowed_user_email="tester@example.com",
        app_secret_key="x",
        app_env="test",
        firestore_use_emulator=True,
    )
    assert require_auth_user(req, settings) == "tester@example.com"
