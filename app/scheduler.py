from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.config import Settings
from app.constants import USAGE_COLLECTIONS
from app.dependencies import (
    build_daily_service,
    build_health_service,
    build_knowledge_service,
    build_urgent_service,
    get_repository,
    get_settings,
)
from app.utils import utc_now


def _job_user_email(settings: Settings) -> str:
    return settings.allowed_user_email or settings.dev_auth_email or "local-user@example.com"


def _record_job_run(job_name: str, status: str, details: dict | None = None) -> None:
    repo = get_repository()
    repo.add(
        USAGE_COLLECTIONS["job_runs"],
        {
            "job_name": job_name,
            "status": status,
            "details": details or {},
            "ran_at": utc_now().isoformat(),
        },
    )


def run_daily_briefing_job() -> None:
    settings = get_settings()
    service = build_daily_service()
    result = service.run(_job_user_email(settings))
    _record_job_run("daily_briefing", "ok", {"events": len(result.get("events", []))})


def run_urgent_scan_job() -> None:
    service = build_urgent_service()
    result = service.scan()
    _record_job_run("urgent_scan", "ok", {"processed": result.get("processed", 0)})


def run_health_reminder_job() -> None:
    repo = get_repository()
    repo.add(
        "notifications",
        {
            "topic": "health",
            "message": "Log meals/drinks/symptoms for this check-in.",
            "created_at": utc_now().isoformat(),
        },
    )
    _record_job_run("health_reminder", "ok")


def run_workout_reminder_job() -> None:
    repo = get_repository()
    repo.add(
        "notifications",
        {
            "topic": "workout",
            "message": "Time for your exercise check-in.",
            "created_at": utc_now().isoformat(),
        },
    )
    _record_job_run("workout_reminder", "ok")


def run_health_weekly_analysis_job() -> None:
    service = build_health_service()
    result = service.weekly_analysis()
    _record_job_run("health_weekly_analysis", "ok", {"triggers": len(result.get("trigger_candidates", []))})


def run_knowledge_rotation_job() -> None:
    service = build_knowledge_service()
    findings = service.rotate_findings(count=5)
    _record_job_run("knowledge_rotation", "ok", {"findings": len(findings)})


def run_retention_cleanup_job() -> None:
    service = build_knowledge_service()
    result = service.retention_cleanup()
    _record_job_run("retention_cleanup", "ok", result)


def create_scheduler(settings: Settings | None = None) -> BackgroundScheduler:
    settings = settings or get_settings()
    tz = ZoneInfo(settings.timezone)
    scheduler = BackgroundScheduler(timezone=tz)

    scheduler.add_job(run_daily_briefing_job, CronTrigger(hour=7, minute=0, timezone=tz), id="daily_briefing")

    scheduler.add_job(run_urgent_scan_job, IntervalTrigger(minutes=30, timezone=tz), id="urgent_scan")

    for hour, minute in [(8, 0), (13, 0), (19, 0)]:
        scheduler.add_job(
            run_health_reminder_job,
            CronTrigger(hour=hour, minute=minute, timezone=tz),
            id=f"health_reminder_{hour}_{minute}",
        )

    for hour, minute in [(7, 0), (17, 0)]:
        scheduler.add_job(
            run_workout_reminder_job,
            CronTrigger(hour=hour, minute=minute, timezone=tz),
            id=f"workout_reminder_{hour}_{minute}",
        )

    scheduler.add_job(
        run_health_weekly_analysis_job,
        CronTrigger(day_of_week="sun", hour=20, minute=0, timezone=tz),
        id="health_weekly_analysis",
    )

    scheduler.add_job(run_knowledge_rotation_job, CronTrigger(minute=0, timezone=tz), id="knowledge_rotation")
    scheduler.add_job(
        run_retention_cleanup_job,
        CronTrigger(hour=2, minute=0, timezone=tz),
        id="retention_cleanup",
    )

    return scheduler


def scheduler_snapshot() -> dict:
    settings = get_settings()
    now = datetime.now(ZoneInfo(settings.timezone)).isoformat()
    return {
        "timezone": settings.timezone,
        "now": now,
    }
