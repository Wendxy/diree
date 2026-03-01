from __future__ import annotations

from datetime import datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app.constants import USAGE_COLLECTIONS
from app.repositories.base import Repository
from app.services.ai import AIClient
from app.services.google_connectors import GmailClient
from app.utils import utc_now


class UrgentService:
    def __init__(
        self,
        repo: Repository,
        gmail_client: GmailClient,
        ai_client: AIClient,
        timezone_name: str,
    ) -> None:
        self.repo = repo
        self.gmail = gmail_client
        self.ai = ai_client
        self.timezone_name = timezone_name

    def _window_bounds(self, now_local: datetime) -> tuple[datetime, datetime]:
        weekday = now_local.weekday() < 5
        if weekday:
            start_t = time(5, 0)
            end_t = time(21, 0)
        else:
            start_t = time(7, 0)
            end_t = time(21, 0)

        start = now_local.replace(hour=start_t.hour, minute=start_t.minute, second=0, microsecond=0)
        end = now_local.replace(hour=end_t.hour, minute=end_t.minute, second=0, microsecond=0)
        return start, end

    def _inside_allowed_window(self, now_local: datetime) -> bool:
        start, end = self._window_bounds(now_local)
        return start <= now_local <= end

    def _next_window_start(self, now_local: datetime) -> datetime:
        start, end = self._window_bounds(now_local)
        if now_local < start:
            return start
        if now_local <= end:
            return now_local

        tomorrow = now_local + timedelta(days=1)
        return self._window_bounds(tomorrow)[0]

    def scan(self) -> dict[str, Any]:
        messages = self.gmail.fetch_recent_messages(hours=1)
        feedback_examples = self.repo.list(USAGE_COLLECTIONS["urgent_feedback"])[-40:]
        now_local = datetime.now(tz=ZoneInfo(self.timezone_name))
        allowed_now = self._inside_allowed_window(now_local)

        noise_senders = {
            row.get("sender", "").strip().lower() for row in self.repo.list(USAGE_COLLECTIONS["noise_senders"])
        }

        processed = []
        for msg in messages:
            sender = msg.get("sender", "").lower().strip()
            if sender in noise_senders:
                continue

            verdict = self.ai.classify_urgency(
                subject=msg.get("subject", ""),
                body=msg.get("body", ""),
                sender=sender,
                examples=feedback_examples,
            )
            status = "ready"
            queued_until = None
            if verdict["label"] == "urgent" and not allowed_now:
                status = "queued"
                queued_until = self._next_window_start(now_local).isoformat()

            payload = {
                "message_id": msg["id"],
                "thread_id": msg.get("thread_id"),
                "sender": sender,
                "subject": msg.get("subject"),
                "body": msg.get("body"),
                "received_at": msg.get("received_at"),
                "urgency_label": verdict["label"],
                "urgency_score": verdict["score"],
                "reason": verdict["reason"],
                "status": status,
                "queued_until": queued_until,
                "created_at": utc_now().isoformat(),
            }
            item_id = self.repo.add(USAGE_COLLECTIONS["urgent_items"], payload)
            payload["id"] = item_id
            self.repo.put(USAGE_COLLECTIONS["emails"], msg["id"], msg)
            processed.append(payload)

        self.release_queued_if_window_open(now_local)
        return {
            "scanned": len(messages),
            "processed": len(processed),
            "allowed_window": allowed_now,
            "items": processed,
        }

    def release_queued_if_window_open(self, now_local: datetime | None = None) -> int:
        if now_local is None:
            now_local = datetime.now(tz=ZoneInfo(self.timezone_name))

        if not self._inside_allowed_window(now_local):
            return 0

        released = 0
        for item in self.repo.list(USAGE_COLLECTIONS["urgent_items"]):
            if item.get("status") != "queued":
                continue
            queued_until = item.get("queued_until")
            if queued_until and datetime.fromisoformat(queued_until) > now_local:
                continue
            item["status"] = "ready"
            item["released_at"] = utc_now().isoformat()
            self.repo.put(USAGE_COLLECTIONS["urgent_items"], item["id"], item)
            released += 1
        return released

    def submit_feedback(self, message_id: str, label: str, note: str | None = None) -> dict[str, Any]:
        payload = {
            "message_id": message_id,
            "label": label,
            "note": note,
            "created_at": utc_now().isoformat(),
        }
        self.repo.add(USAGE_COLLECTIONS["urgent_feedback"], payload)
        return payload

    def add_noise_sender(self, sender: str, reason: str | None = None) -> dict[str, Any]:
        normalized = sender.strip().lower()
        payload = {
            "sender": normalized,
            "reason": reason,
            "created_at": utc_now().isoformat(),
        }
        self.repo.put(USAGE_COLLECTIONS["noise_senders"], normalized, payload)
        return payload

    def list_items(self) -> list[dict[str, Any]]:
        items = self.repo.list(USAGE_COLLECTIONS["urgent_items"])
        return sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)
