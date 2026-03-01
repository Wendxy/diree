from __future__ import annotations

from app.config import Settings
from app.scheduler import create_scheduler


def test_scheduler_uses_configured_timezone_and_jobs() -> None:
    settings = Settings(
        app_secret_key="x",
        app_env="test",
        firestore_use_emulator=True,
        timezone="Australia/Sydney",
    )
    scheduler = create_scheduler(settings)
    try:
        jobs = {job.id for job in scheduler.get_jobs()}
        assert str(scheduler.timezone) == "Australia/Sydney"
        assert "daily_briefing" in jobs
        assert "urgent_scan" in jobs
        assert "health_weekly_analysis" in jobs
        assert "knowledge_rotation" in jobs
        assert "retention_cleanup" in jobs
    finally:
        if scheduler.running:
            scheduler.shutdown(wait=False)
