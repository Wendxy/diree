from __future__ import annotations

from typing import Any

from app.constants import USAGE_COLLECTIONS
from app.repositories.base import Repository
from app.services.journal import MarkdownJournalWriter
from app.utils import local_now, utc_now


class WorkoutService:
    def __init__(self, repo: Repository, journal: MarkdownJournalWriter, timezone_name: str) -> None:
        self.repo = repo
        self.journal = journal
        self.timezone_name = timezone_name

    def add_entry(self, payload: dict[str, Any]) -> dict[str, Any]:
        now_local = local_now(self.timezone_name)
        row = {
            **payload,
            "created_at": utc_now().isoformat(),
            "local_date": now_local.date().isoformat(),
        }
        entry_id = self.repo.add(USAGE_COLLECTIONS["workout_entries"], row)
        row["id"] = entry_id

        detail = payload.get("exercise") or payload.get("note") or "entry"
        if payload.get("reps") is not None or payload.get("weight_kg") is not None:
            detail = f"{detail} reps={payload.get('reps')} weight_kg={payload.get('weight_kg')}"

        self.journal.append_entry("workout", row["local_date"], f"[{row['entry_type']}] {detail}")
        return row

    def list_entries(self, date_str: str | None = None) -> list[dict[str, Any]]:
        rows = self.repo.list(USAGE_COLLECTIONS["workout_entries"])
        if date_str:
            rows = [x for x in rows if x.get("local_date") == date_str]
        return sorted(rows, key=lambda x: x.get("created_at", ""), reverse=True)
