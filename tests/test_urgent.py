from __future__ import annotations


def test_noise_sender_never_classified(client) -> None:
    add = client.post("/urgent/noise-senders", json={"sender": "newsletter@updates.io"})
    assert add.status_code == 200

    scan = client.post("/jobs/run/urgent-scan")
    assert scan.status_code == 200

    items = client.get("/urgent/items").json()["data"]["items"]
    senders = {item["sender"] for item in items}
    assert "newsletter@updates.io" not in senders


def test_outside_window_messages_are_queued(client) -> None:
    from app.dependencies import build_urgent_service

    service = build_urgent_service()
    service._inside_allowed_window = lambda now: False  # type: ignore[method-assign]
    service._next_window_start = lambda now: now  # type: ignore[method-assign]

    result = service.scan()
    assert result["processed"] >= 1
    assert any(item["status"] == "queued" for item in result["items"] if item["urgency_label"] == "urgent")


def test_feedback_is_stored(client) -> None:
    client.post("/jobs/run/urgent-scan")
    items = client.get("/urgent/items").json()["data"]["items"]
    assert items

    target = items[0]["message_id"]
    feedback = client.post(
        "/urgent/feedback",
        json={"message_id": target, "label": "not_urgent", "note": "Not time-sensitive"},
    )
    assert feedback.status_code == 200
    assert feedback.json()["data"]["message_id"] == target
