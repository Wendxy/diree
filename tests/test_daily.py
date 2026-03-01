from __future__ import annotations


def test_daily_briefing_contains_calendar_and_email_context(client) -> None:
    resp = client.post("/jobs/run/daily-briefing")
    assert resp.status_code == 200
    data = resp.json()["data"]

    assert data["events"]
    assert data["related_threads"]
    assert data["highlights"]

    widget = client.get("/widgets/daily?format=json")
    assert widget.status_code == 200
    assert widget.json()["events"]
