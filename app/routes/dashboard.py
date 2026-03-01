from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from app.dependencies import (
    get_current_user,
    get_daily_service,
    get_health_service,
    get_knowledge_service,
    get_urgent_service,
    get_workout_service,
)
from app.services.daily import DailyBriefingService
from app.services.health import HealthService
from app.services.knowledge import KnowledgeService
from app.services.urgent import UrgentService
from app.services.workout import WorkoutService

router = APIRouter(tags=["dashboard"])
templates = Jinja2Templates(directory="app/templates")


def _wants_json(request: Request) -> bool:
    return request.query_params.get("format") == "json"


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    user_email: str = Depends(get_current_user),
    daily: DailyBriefingService = Depends(get_daily_service),
    urgent: UrgentService = Depends(get_urgent_service),
    health: HealthService = Depends(get_health_service),
    workout: WorkoutService = Depends(get_workout_service),
    knowledge: KnowledgeService = Depends(get_knowledge_service),
):
    context = {
        "request": request,
        "user_email": user_email,
        "daily": daily.latest(),
        "urgent": urgent.list_items()[:10],
        "health": health.list_entries(date.today().isoformat())[:10],
        "workout": workout.list_entries(date.today().isoformat())[:10],
        "knowledge": knowledge.current_findings(),
    }
    return templates.TemplateResponse("dashboard.html", context)


@router.get("/widgets/daily")
def widget_daily(
    request: Request,
    _: str = Depends(get_current_user),
    service: DailyBriefingService = Depends(get_daily_service),
):
    data = service.latest()
    if _wants_json(request):
        return JSONResponse(data)
    return templates.TemplateResponse("widgets/daily.html", {"request": request, "data": data})


@router.get("/widgets/urgent")
def widget_urgent(
    request: Request,
    _: str = Depends(get_current_user),
    service: UrgentService = Depends(get_urgent_service),
):
    items = service.list_items()[:20]
    if _wants_json(request):
        return JSONResponse({"items": items})
    return templates.TemplateResponse("widgets/urgent.html", {"request": request, "items": items})


@router.get("/widgets/health")
def widget_health(
    request: Request,
    _: str = Depends(get_current_user),
    service: HealthService = Depends(get_health_service),
):
    rows = service.list_entries(date.today().isoformat())
    if _wants_json(request):
        return JSONResponse({"entries": rows})
    return templates.TemplateResponse("widgets/health.html", {"request": request, "entries": rows})


@router.get("/widgets/workout")
def widget_workout(
    request: Request,
    _: str = Depends(get_current_user),
    service: WorkoutService = Depends(get_workout_service),
):
    rows = service.list_entries(date.today().isoformat())
    if _wants_json(request):
        return JSONResponse({"entries": rows})
    return templates.TemplateResponse("widgets/workout.html", {"request": request, "entries": rows})


@router.get("/widgets/knowledge")
def widget_knowledge(
    request: Request,
    _: str = Depends(get_current_user),
    service: KnowledgeService = Depends(get_knowledge_service),
):
    data = service.current_findings()
    if _wants_json(request):
        return JSONResponse(data)
    return templates.TemplateResponse("widgets/knowledge.html", {"request": request, "data": data})
