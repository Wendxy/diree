from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> TestClient:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("APP_DISABLE_SCHEDULER", "true")
    monkeypatch.setenv("DEV_AUTH_EMAIL", "tester@example.com")
    monkeypatch.setenv("ALLOWED_USER_EMAIL", "tester@example.com")
    monkeypatch.setenv("APP_SECRET_KEY", "test-secret")
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("X_BEARER_TOKEN", "dummy-token")

    from app.config import get_settings
    from app.dependencies import (
        get_ai_client,
        get_calendar_client,
        get_crm_enricher,
        get_gmail_client,
        get_journal_writer,
        get_repository,
        get_x_client,
    )

    get_settings.cache_clear()
    get_repository.cache_clear()
    get_ai_client.cache_clear()
    get_calendar_client.cache_clear()
    get_gmail_client.cache_clear()
    get_crm_enricher.cache_clear()
    get_x_client.cache_clear()
    get_journal_writer.cache_clear()

    from app.main import create_app

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
