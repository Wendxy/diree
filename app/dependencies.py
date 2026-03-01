from __future__ import annotations

from functools import lru_cache

from fastapi import Depends, Request

from app.auth import require_auth_user
from app.config import Settings, get_settings
from app.repositories.base import Repository
from app.repositories.firestore import FirestoreRepository
from app.repositories.memory import MemoryRepository
from app.services.ai import AIClient
from app.services.crm import CRMEnricher
from app.services.daily import DailyBriefingService
from app.services.google_connectors import GmailClient, GoogleCalendarClient
from app.services.health import HealthService
from app.services.journal import MarkdownJournalWriter
from app.services.knowledge import KnowledgeService
from app.services.urgent import UrgentService
from app.services.workout import WorkoutService
from app.services.x_connector import XClient


@lru_cache(maxsize=1)
def get_repository() -> Repository:
    settings = get_settings()
    if settings.app_env == "test":
        return MemoryRepository()
    return FirestoreRepository(settings=settings)


@lru_cache(maxsize=1)
def get_ai_client() -> AIClient:
    settings = get_settings()
    return AIClient(api_key=settings.openai_api_key)


@lru_cache(maxsize=1)
def get_calendar_client() -> GoogleCalendarClient:
    return GoogleCalendarClient()


@lru_cache(maxsize=1)
def get_gmail_client() -> GmailClient:
    return GmailClient()


@lru_cache(maxsize=1)
def get_crm_enricher() -> CRMEnricher:
    return CRMEnricher()


@lru_cache(maxsize=1)
def get_x_client() -> XClient | None:
    settings = get_settings()
    if not settings.x_bearer_token:
        return None
    return XClient(bearer_token=settings.x_bearer_token)


@lru_cache(maxsize=1)
def get_journal_writer() -> MarkdownJournalWriter:
    settings = get_settings()
    return MarkdownJournalWriter(settings.data_dir)


def get_daily_service(
    repo: Repository = Depends(get_repository),
    calendar: GoogleCalendarClient = Depends(get_calendar_client),
    gmail: GmailClient = Depends(get_gmail_client),
    ai: AIClient = Depends(get_ai_client),
    crm: CRMEnricher = Depends(get_crm_enricher),
    settings: Settings = Depends(get_settings),
) -> DailyBriefingService:
    return DailyBriefingService(repo, calendar, gmail, ai, crm, settings.timezone)


def get_urgent_service(
    repo: Repository = Depends(get_repository),
    gmail: GmailClient = Depends(get_gmail_client),
    ai: AIClient = Depends(get_ai_client),
    settings: Settings = Depends(get_settings),
) -> UrgentService:
    return UrgentService(repo, gmail, ai, settings.timezone)


def get_health_service(
    repo: Repository = Depends(get_repository),
    journal: MarkdownJournalWriter = Depends(get_journal_writer),
    settings: Settings = Depends(get_settings),
) -> HealthService:
    return HealthService(repo, journal, settings.timezone)


def get_workout_service(
    repo: Repository = Depends(get_repository),
    journal: MarkdownJournalWriter = Depends(get_journal_writer),
    settings: Settings = Depends(get_settings),
) -> WorkoutService:
    return WorkoutService(repo, journal, settings.timezone)


def get_knowledge_service(
    repo: Repository = Depends(get_repository),
    ai: AIClient = Depends(get_ai_client),
    x_client: XClient | None = Depends(get_x_client),
) -> KnowledgeService:
    return KnowledgeService(repo=repo, ai=ai, x_client=x_client)


def build_daily_service() -> DailyBriefingService:
    settings = get_settings()
    return DailyBriefingService(
        repo=get_repository(),
        calendar_client=get_calendar_client(),
        gmail_client=get_gmail_client(),
        ai_client=get_ai_client(),
        crm_enricher=get_crm_enricher(),
        timezone_name=settings.timezone,
    )


def build_urgent_service() -> UrgentService:
    settings = get_settings()
    return UrgentService(
        repo=get_repository(),
        gmail_client=get_gmail_client(),
        ai_client=get_ai_client(),
        timezone_name=settings.timezone,
    )


def build_health_service() -> HealthService:
    settings = get_settings()
    return HealthService(repo=get_repository(), journal=get_journal_writer(), timezone_name=settings.timezone)


def build_workout_service() -> WorkoutService:
    settings = get_settings()
    return WorkoutService(repo=get_repository(), journal=get_journal_writer(), timezone_name=settings.timezone)


def build_knowledge_service() -> KnowledgeService:
    return KnowledgeService(repo=get_repository(), ai=get_ai_client(), x_client=get_x_client())


def get_current_user(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> str:
    return require_auth_user(request, settings)
