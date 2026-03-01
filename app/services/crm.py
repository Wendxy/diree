from __future__ import annotations

from typing import Any


class CRMEnricher:
    """Stub interface for phase 1.1 HubSpot enrichment."""

    def enrich_attendees(self, attendees: list[dict[str, Any]]) -> list[dict[str, Any]]:
        enriched: list[dict[str, Any]] = []
        for attendee in attendees:
            row = dict(attendee)
            row["crm_context"] = {
                "status": "deferred",
                "note": "HubSpot enrichment planned for phase 1.1",
            }
            enriched.append(row)
        return enriched
