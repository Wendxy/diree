from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.dependencies import get_current_user, get_daily_service, get_urgent_service
from app.models import NoiseSenderIn, UrgentFeedbackIn
from app.services.daily import DailyBriefingService
from app.services.urgent import UrgentService

router = APIRouter(tags=["daily", "urgent"])


@router.post("/jobs/run/daily-briefing")
def run_daily(
    user_email: str = Depends(get_current_user),
    service: DailyBriefingService = Depends(get_daily_service),
):
    return JSONResponse({"status": "ok", "data": service.run(user_email)})


@router.post("/jobs/run/urgent-scan")
def run_urgent(
    _: str = Depends(get_current_user),
    service: UrgentService = Depends(get_urgent_service),
):
    return JSONResponse({"status": "ok", "data": service.scan()})


@router.post("/urgent/feedback")
def urgent_feedback(
    payload: UrgentFeedbackIn,
    _: str = Depends(get_current_user),
    service: UrgentService = Depends(get_urgent_service),
):
    return JSONResponse({"status": "ok", "data": service.submit_feedback(payload.message_id, payload.label, payload.note)})


@router.post("/urgent/noise-senders")
def add_noise_sender(
    payload: NoiseSenderIn,
    _: str = Depends(get_current_user),
    service: UrgentService = Depends(get_urgent_service),
):
    return JSONResponse({"status": "ok", "data": service.add_noise_sender(payload.sender, payload.reason)})


@router.get("/urgent/items")
def list_urgent(
    _: str = Depends(get_current_user),
    service: UrgentService = Depends(get_urgent_service),
):
    return JSONResponse({"status": "ok", "data": {"items": service.list_items()}})
