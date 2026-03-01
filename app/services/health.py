from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from statistics import mean
from typing import Any

from app.constants import USAGE_COLLECTIONS
from app.repositories.base import Repository
from app.services.journal import MarkdownJournalWriter
from app.utils import local_now, utc_now


class HealthService:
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
        entry_id = self.repo.add(USAGE_COLLECTIONS["health_entries"], row)
        row["id"] = entry_id

        summary = row["text"]
        if row.get("severity") is not None:
            summary += f" (severity {row['severity']})"
        self.journal.append_entry("health", row["local_date"], f"[{row['entry_type']}] {summary}")

        return row

    def list_entries(self, date_str: str | None = None) -> list[dict[str, Any]]:
        rows = self.repo.list(USAGE_COLLECTIONS["health_entries"])
        if date_str:
            rows = [x for x in rows if x.get("local_date") == date_str]
        return sorted(rows, key=lambda x: x.get("created_at", ""), reverse=True)

    def weekly_analysis(self) -> dict[str, Any]:
        rows = self.repo.list(USAGE_COLLECTIONS["health_entries"])
        symptoms = [x for x in rows if x.get("entry_type") == "symptom" and x.get("severity") is not None]
        foods = [x for x in rows if x.get("entry_type") in {"food", "drink"}]

        by_food: dict[str, list[int]] = defaultdict(list)
        for sym in symptoms:
            sym_dt = datetime.fromisoformat(sym["created_at"])
            for food in foods:
                food_dt = datetime.fromisoformat(food["created_at"])
                diff_hours = (sym_dt - food_dt).total_seconds() / 3600
                if 0 <= diff_hours <= 24:
                    by_food[food["text"].lower()].append(int(sym["severity"]))

        triggers = []
        for food_name, severities in by_food.items():
            if len(severities) < 2:
                continue
            triggers.append(
                {
                    "food": food_name,
                    "avg_symptom_severity": round(mean(severities), 2),
                    "sample_count": len(severities),
                }
            )

        result = {
            "generated_at": utc_now().isoformat(),
            "trigger_candidates": sorted(
                triggers,
                key=lambda x: (x["avg_symptom_severity"], x["sample_count"]),
                reverse=True,
            ),
        }
        self.repo.put(USAGE_COLLECTIONS["app_settings"], "health_weekly_latest", result)
        return result
