from __future__ import annotations


class _FakeResponse:
    def __init__(self, text: str):
        self.text = text
        self.status_code = 200

    def raise_for_status(self) -> None:
        return None


def test_x_thread_ingests_linked_article(client, monkeypatch) -> None:
    import app.services.knowledge as knowledge_module

    monkeypatch.setattr(
        knowledge_module.requests,
        "get",
        lambda url, timeout=20: _FakeResponse("<html><body><h1>Linked article body</h1></body></html>"),
    )

    resp = client.post("/ingest/x-thread", json={"thread_url": "https://x.com/some/thread", "topic": "markets"})
    assert resp.status_code == 200
    payload = resp.json()["data"]
    assert payload["source_type"] == "x_thread"
    assert payload["linked_sources"]


def test_hourly_findings_avoid_recent_duplicates(client) -> None:
    from app.dependencies import build_knowledge_service

    service = build_knowledge_service()

    # Create enough chunks so two rotations can avoid overlap.
    service.ingest_pdf(
        url=None,
        text=" ".join([f"chunk-{idx} data" for idx in range(500)]),
        title="bulk-doc",
        topic="health",
    )

    first = service.rotate_findings(count=5)
    second = service.rotate_findings(count=5)
    assert len(first) == 5
    assert len(second) == 5

    first_ids = {x["chunk_id"] for x in first}
    second_ids = {x["chunk_id"] for x in second}
    assert first_ids.isdisjoint(second_ids)


def test_knowledge_query_returns_ranked_results(client) -> None:
    client.post(
        "/ingest/pdf",
        json={
            "text": "FastAPI scheduling with APScheduler and Firestore integration patterns",
            "title": "agent-notes",
            "topic": "engineering",
        },
    )
    resp = client.post("/knowledge/query", json={"query": "How to schedule jobs with FastAPI", "limit": 3})
    assert resp.status_code == 200
    results = resp.json()["data"]["results"]
    assert results
    assert "score" in results[0]
