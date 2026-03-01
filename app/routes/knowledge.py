from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.dependencies import get_current_user, get_knowledge_service
from app.models import (
    IngestPDFIn,
    IngestURLIn,
    IngestXThreadIn,
    IngestYouTubeIn,
    KnowledgeExploreIn,
    KnowledgeQueryIn,
)
from app.services.knowledge import KnowledgeService

router = APIRouter(tags=["knowledge"])


@router.post("/ingest/url")
def ingest_url(
    payload: IngestURLIn,
    _: str = Depends(get_current_user),
    service: KnowledgeService = Depends(get_knowledge_service),
):
    source = service.ingest_url(payload.url, topic=payload.topic)
    return JSONResponse({"status": "ok", "data": source})


@router.post("/ingest/pdf")
def ingest_pdf(
    payload: IngestPDFIn,
    _: str = Depends(get_current_user),
    service: KnowledgeService = Depends(get_knowledge_service),
):
    source = service.ingest_pdf(payload.url, payload.text, payload.title, payload.topic)
    return JSONResponse({"status": "ok", "data": source})


@router.post("/ingest/youtube")
def ingest_youtube(
    payload: IngestYouTubeIn,
    _: str = Depends(get_current_user),
    service: KnowledgeService = Depends(get_knowledge_service),
):
    source = service.ingest_youtube(payload.video_url, payload.transcript, payload.topic)
    return JSONResponse({"status": "ok", "data": source})


@router.post("/ingest/x-thread")
def ingest_x_thread(
    payload: IngestXThreadIn,
    _: str = Depends(get_current_user),
    service: KnowledgeService = Depends(get_knowledge_service),
):
    source = service.ingest_x_thread(payload.thread_url, payload.topic)
    return JSONResponse({"status": "ok", "data": source})


@router.post("/knowledge/query")
def query_knowledge(
    payload: KnowledgeQueryIn,
    _: str = Depends(get_current_user),
    service: KnowledgeService = Depends(get_knowledge_service),
):
    rows = service.query(payload.query, limit=payload.limit)
    return JSONResponse({"status": "ok", "data": {"results": rows}})


@router.post("/knowledge/explore-topic")
def explore_topic(
    payload: KnowledgeExploreIn,
    _: str = Depends(get_current_user),
    service: KnowledgeService = Depends(get_knowledge_service),
):
    result = service.explore_topic(payload.topic, limit=payload.limit)
    return JSONResponse({"status": "ok", "data": result})
