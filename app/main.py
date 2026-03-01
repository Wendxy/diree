from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.config import get_settings
from app.routes import auth, daily_urgent, dashboard, health_workout, knowledge, system
from app.scheduler import create_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    scheduler = None
    if not settings.app_disable_scheduler:
        scheduler = create_scheduler(settings)
        scheduler.start()
    app.state.scheduler = scheduler
    try:
        yield
    finally:
        if scheduler is not None:
            scheduler.shutdown(wait=False)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    app.add_middleware(SessionMiddleware, secret_key=settings.app_secret_key)
    app.mount("/static", StaticFiles(directory="app/static"), name="static")

    app.include_router(system.router)
    app.include_router(auth.router)
    app.include_router(dashboard.router)
    app.include_router(daily_urgent.router)
    app.include_router(health_workout.router)
    app.include_router(knowledge.router)

    return app


app = create_app()
