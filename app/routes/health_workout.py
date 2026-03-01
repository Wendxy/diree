from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse

from app.config import Settings, get_settings
from app.dependencies import get_current_user, get_health_service, get_workout_service
from app.models import HealthEntryIn, WorkoutEntryIn
from app.services.health import HealthService
from app.services.workout import WorkoutService

router = APIRouter(tags=["health", "workout"])


@router.post("/health/entries")
def create_health_entry(
    payload: HealthEntryIn,
    _: str = Depends(get_current_user),
    service: HealthService = Depends(get_health_service),
):
    return JSONResponse({"status": "ok", "data": service.add_entry(payload.model_dump())})


@router.post("/workout/entries")
def create_workout_entry(
    payload: WorkoutEntryIn,
    _: str = Depends(get_current_user),
    service: WorkoutService = Depends(get_workout_service),
):
    return JSONResponse({"status": "ok", "data": service.add_entry(payload.model_dump())})


@router.get("/journal/health/{date_str}")
def get_health_journal(
    date_str: str,
    _: str = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
):
    path = Path(settings.data_dir) / "journal" / "health" / f"{date_str}.md"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Journal entry not found")
    return PlainTextResponse(path.read_text(encoding="utf-8"))


@router.get("/journal/workout/{date_str}")
def get_workout_journal(
    date_str: str,
    _: str = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
):
    path = Path(settings.data_dir) / "journal" / "workout" / f"{date_str}.md"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Journal entry not found")
    return PlainTextResponse(path.read_text(encoding="utf-8"))
