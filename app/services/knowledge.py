from __future__ import annotations

import random
import re
from datetime import datetime, timedelta
from typing import Any

import requests

from app.constants import USAGE_COLLECTIONS
from app.repositories.base import Repository
from app.services.ai import AIClient, cosine_similarity
from app.services.x_connector import XClient
from app.utils import utc_now


def _strip_html(html: str) -> str:
    text = re.sub(r"<script[\\s\\S]*?</script>", " ", html, flags=re.IGNORECASE)
    text = re.sub(r"<style[\\s\\S]*?</style>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\\s+", " ", text)
    return text.strip()


def _chunk_text(text: str, chunk_size: int = 650, overlap: int = 80) -> list[str]:
    if not text:
        return []
    out: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        out.append(text[start:end])
        if end == len(text):
            break
        start = max(0, end - overlap)
    return out


class KnowledgeService:
    def __init__(self, repo: Repository, ai: AIClient, x_client: XClient | None = None) -> None:
        self.repo = repo
        self.ai = ai
        self.x_client = x_client

    def ingest_url(self, url: str, topic: str | None = None, source_type: str = "web") -> dict[str, Any]:
        resp = requests.get(url, timeout=20)
        resp.raise_for_status()
        text = _strip_html(resp.text)
        return self._store_source(
            source_type=source_type,
            title=url,
            url=url,
            text=text,
            topic=topic,
        )

    def ingest_pdf(self, url: str | None, text: str | None, title: str | None, topic: str | None) -> dict[str, Any]:
        body = text or ""
        if url and not body:
            resp = requests.get(url, timeout=20)
            resp.raise_for_status()
            # Local-first simplification: store binary metadata only if text extraction unavailable.
            body = f"PDF ingested from {url}. Provide extracted text in future for richer RAG."

        return self._store_source(
            source_type="pdf",
            title=title or url or "pdf-source",
            url=url,
            text=body,
            topic=topic,
        )

    def ingest_youtube(self, video_url: str, transcript: str | None, topic: str | None) -> dict[str, Any]:
        body = transcript or f"Transcript placeholder for {video_url}."
        return self._store_source(
            source_type="youtube",
            title=video_url,
            url=video_url,
            text=body,
            topic=topic,
        )

    def ingest_x_thread(self, thread_url: str, topic: str | None) -> dict[str, Any]:
        if self.x_client is None:
            thread = {
                "thread_url": thread_url,
                "posts": [{"id": "fallback-1", "text": "Thread ingestion placeholder text."}],
                "linked_urls": [],
            }
        else:
            thread = self.x_client.fetch_thread(thread_url)

        joined = "\n".join(post["text"] for post in thread["posts"])
        source = self._store_source(
            source_type="x_thread",
            title=thread_url,
            url=thread_url,
            text=joined,
            topic=topic,
        )

        linked_sources: list[dict[str, Any]] = []
        for linked_url in thread.get("linked_urls", []):
            try:
                linked = self.ingest_url(linked_url, topic=topic, source_type="linked_article")
                linked_sources.append(linked)
            except Exception:
                continue

        source["linked_sources"] = linked_sources
        return source

    def _store_source(
        self,
        source_type: str,
        title: str,
        url: str | None,
        text: str,
        topic: str | None,
    ) -> dict[str, Any]:
        now = utc_now().isoformat()
        entities = self.ai.extract_entities(text)
        source_payload = {
            "source_type": source_type,
            "title": title,
            "url": url,
            "text": text,
            "topic": topic,
            "entities": entities,
            "created_at": now,
            "retention_expires_at": (datetime.fromisoformat(now) + timedelta(days=180)).isoformat(),
        }
        source_id = self.repo.add(USAGE_COLLECTIONS["knowledge_sources"], source_payload)
        source_payload["id"] = source_id

        chunks = _chunk_text(text)
        for idx, chunk in enumerate(chunks):
            emb = self.ai.embedding(chunk)
            self.repo.add(
                USAGE_COLLECTIONS["knowledge_chunks"],
                {
                    "source_id": source_id,
                    "chunk_index": idx,
                    "text": chunk,
                    "embedding": emb,
                    "created_at": now,
                    "source_type": source_type,
                    "source_weight": self._source_weight(source_type),
                    "retention_expires_at": source_payload["retention_expires_at"],
                },
            )

        return source_payload

    def _source_weight(self, source_type: str) -> float:
        weights = {
            "x_thread": 0.85,
            "linked_article": 0.95,
            "web": 0.9,
            "youtube": 0.88,
            "pdf": 0.92,
        }
        return weights.get(source_type, 0.8)

    def rotate_findings(self, count: int = 5) -> list[dict[str, Any]]:
        chunks = self.repo.list(USAGE_COLLECTIONS["knowledge_chunks"])
        if not chunks:
            return []

        cutoff = utc_now() - timedelta(hours=24)
        recent_findings = [
            f for f in self.repo.list(USAGE_COLLECTIONS["knowledge_findings"])
            if f.get("created_at") and datetime.fromisoformat(f["created_at"]) >= cutoff
        ]
        excluded_chunk_ids = {f.get("chunk_id") for f in recent_findings}

        candidates = [c for c in chunks if c.get("id") not in excluded_chunk_ids]
        if len(candidates) < count:
            candidates = chunks

        random.shuffle(candidates)
        selected = candidates[:count]
        findings: list[dict[str, Any]] = []
        for chunk in selected:
            summary = self.ai.summarize(chunk.get("text", ""), max_items=1)
            finding = {
                "chunk_id": chunk.get("id"),
                "source_id": chunk.get("source_id"),
                "summary_short": summary[0] if summary else chunk.get("text", "")[:140],
                "created_at": utc_now().isoformat(),
            }
            self.repo.add(USAGE_COLLECTIONS["knowledge_findings"], finding)
            findings.append(finding)

        self.repo.put(
            USAGE_COLLECTIONS["app_settings"],
            "knowledge_current",
            {"findings": findings, "generated_at": utc_now().isoformat()},
        )
        return findings

    def current_findings(self) -> dict[str, Any]:
        return self.repo.get(USAGE_COLLECTIONS["app_settings"], "knowledge_current") or {
            "generated_at": None,
            "findings": [],
        }

    def query(self, query_text: str, limit: int = 5) -> list[dict[str, Any]]:
        q_vec = self.ai.embedding(query_text)
        now = utc_now()
        results: list[dict[str, Any]] = []

        for chunk in self.repo.list(USAGE_COLLECTIONS["knowledge_chunks"]):
            sim = cosine_similarity(q_vec, chunk.get("embedding", []))
            created_at = chunk.get("created_at")
            recency_boost = 0.0
            if created_at:
                age_days = max(0.0, (now - datetime.fromisoformat(created_at)).total_seconds() / 86400)
                recency_boost = max(0.0, 1.0 - (age_days / 30.0)) * 0.15

            source_weight = float(chunk.get("source_weight", 0.8)) * 0.15
            score = sim * 0.7 + recency_boost + source_weight

            results.append(
                {
                    "chunk_id": chunk.get("id"),
                    "source_id": chunk.get("source_id"),
                    "text": chunk.get("text"),
                    "score": round(score, 4),
                }
            )

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:limit]

    def explore_topic(self, topic: str, limit: int = 12) -> dict[str, Any]:
        matches = [
            src
            for src in self.repo.list(USAGE_COLLECTIONS["knowledge_sources"])
            if (src.get("topic") or "").lower() == topic.lower()
        ]

        if not matches:
            top_chunks = self.query(topic, limit=limit)
        else:
            source_ids = {x["id"] for x in matches}
            candidate_chunks = [
                c for c in self.repo.list(USAGE_COLLECTIONS["knowledge_chunks"]) if c.get("source_id") in source_ids
            ]
            top_chunks = [
                {
                    "chunk_id": c["id"],
                    "source_id": c["source_id"],
                    "text": c["text"],
                    "score": 1.0,
                }
                for c in candidate_chunks[:limit]
            ]

        evidence = []
        for idx, ch in enumerate(top_chunks, start=1):
            evidence.append({
                "citation": f"[{idx}]",
                "source_id": ch["source_id"],
                "chunk_id": ch["chunk_id"],
                "excerpt": ch["text"][:200],
            })

        combined = "\n".join(x["text"] for x in top_chunks)
        summary_points = self.ai.summarize(combined, max_items=8)
        return {
            "topic": topic,
            "summary": summary_points,
            "evidence": evidence,
        }

    def retention_cleanup(self, now: datetime | None = None) -> dict[str, Any]:
        now = now or utc_now()
        removed = 0
        for collection in [USAGE_COLLECTIONS["knowledge_sources"], USAGE_COLLECTIONS["knowledge_chunks"], USAGE_COLLECTIONS["emails"]]:
            for item in self.repo.list(collection):
                expiry = item.get("retention_expires_at")
                if not expiry:
                    continue
                if datetime.fromisoformat(expiry) <= now:
                    self.repo.delete(collection, item["id"])
                    removed += 1
        return {"removed": removed, "ran_at": now.isoformat()}
