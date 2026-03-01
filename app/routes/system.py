from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.config import Settings, get_settings
from app.dependencies import get_current_user
from app.scheduler import scheduler_snapshot

router = APIRouter(tags=["system"])


@router.get("/")
def root(settings: Settings = Depends(get_settings)):
    return JSONResponse({"status": "ok", "app": settings.app_name})


@router.get("/healthz")
def healthz():
    return JSONResponse({"status": "ok"})


@router.get("/settings")
def app_settings(_: str = Depends(get_current_user), settings: Settings = Depends(get_settings)):
    return JSONResponse(
        {
            "status": "ok",
            "data": {
                "timezone": settings.timezone,
                "firestore_project_id": settings.firestore_project_id,
                "firestore_use_emulator": settings.firestore_use_emulator,
            },
        }
    )


@router.get("/scheduler/snapshot")
def get_scheduler_snapshot(_: str = Depends(get_current_user)):
    return JSONResponse({"status": "ok", "data": scheduler_snapshot()})
