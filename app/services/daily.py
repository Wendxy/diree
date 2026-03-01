from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any

from app.constants import USAGE_COLLECTIONS
from app.repositories.base import Repository
from app.services.ai import AIClient
from app.services.crm import CRMEnricher
from app.services.google_connectors import GmailClient, GoogleCalendarClient
from app.utils import utc_now


class DailyBriefingService:
    def __init__(
        self,
        repo: Repository,
        calendar_client: GoogleCalendarClient,
        gmail_client: GmailClient,
        ai_client: AIClient,
        crm_enricher: CRMEnricher,
        timezone_name: str,
    ) -> None:
        self.repo = repo
        self.calendar = calendar_client
        self.gmail = gmail_client
        self.ai = ai_client
        self.crm_enricher = crm_enricher
        self.timezone_name = timezone_name

    def run(self, user_email: str) -> dict[str, Any]:
        events = self.calendar.fetch_today_events(user_email=user_email, timezone_name=self.timezone_name)
        by_attendee: dict[str, list[dict[str, Any]]] = defaultdict(list)

        for event in events:
            self.repo.put(USAGE_COLLECTIONS["events"], event["id"], event)
            attendees = event.get("attendees", [])
            for attendee in attendees:
                by_attendee[attendee.get("email", "")].append(event)

        attendee_emails = [x for x in by_attendee.keys() if x]
        related_threads = self.gmail.search_threads_for_attendees(attendee_emails)
        for thread in related_threads:
            self.repo.put(USAGE_COLLECTIONS["email_threads"], thread["thread_id"], thread)

        commitments: list[dict[str, Any]] = []
        for thread in related_threads:
            for item in self.ai.extract_action_items(thread.get("snippet", "")):
                payload = {
                    "thread_id": thread["thread_id"],
                    "title": item["title"],
                    "status": "pending",
                    "type": "commitment",
                    "created_at": utc_now().isoformat(),
                }
                item_id = self.repo.add(USAGE_COLLECTIONS["action_items"], payload)
                payload["id"] = item_id
                commitments.append(payload)

        highlights = []
        for event in events:
            attendee_context = self.crm_enricher.enrich_attendees(event.get("attendees", []))
            person_names = [x.get("name") or x.get("email") for x in attendee_context]
            highlights.append(f"{event.get('title')} with {', '.join(person_names)}")

        summary = {
            "date": date.today().isoformat(),
            "generated_at": utc_now().isoformat(),
            "events": events,
            "related_threads": related_threads,
            "action_items": commitments,
            "highlights": highlights,
        }
        self.repo.put(USAGE_COLLECTIONS["app_settings"], "daily_latest", summary)
        return summary

    def latest(self) -> dict[str, Any]:
        return self.repo.get(USAGE_COLLECTIONS["app_settings"], "daily_latest") or {
            "date": date.today().isoformat(),
            "generated_at": None,
            "events": [],
            "related_threads": [],
            "action_items": [],
            "highlights": [],
        }
