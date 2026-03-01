from __future__ import annotations


def test_symptom_requires_severity(client) -> None:
    resp = client.post("/health/entries", json={"entry_type": "symptom", "text": "Headache"})
    assert resp.status_code == 422


def test_health_entry_persists_and_markdown(client) -> None:
    resp = client.post(
        "/health/entries",
        json={
            "entry_type": "symptom",
            "text": "Bloating after lunch",
            "severity": 4,
        },
    )
    assert resp.status_code == 200
    payload = resp.json()["data"]
    assert payload["entry_type"] == "symptom"

    journal = client.get(f"/journal/health/{payload['local_date']}")
    assert journal.status_code == 200
    assert "Bloating after lunch" in journal.text


def test_workout_entry_persists_and_markdown(client) -> None:
    resp = client.post(
        "/workout/entries",
        json={
            "entry_type": "set",
            "session_id": "session-1",
            "exercise": "Squat",
            "reps": 8,
            "weight_kg": 60,
        },
    )
    assert resp.status_code == 200
    payload = resp.json()["data"]

    journal = client.get(f"/journal/workout/{payload['local_date']}")
    assert journal.status_code == 200
    assert "Squat" in journal.text
