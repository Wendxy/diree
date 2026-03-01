from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any


class GoogleCalendarClient:
    """Stub-friendly connector; replace stub fetch with Google API calls in production."""

    def fetch_today_events(self, user_email: str, timezone_name: str) -> list[dict[str, Any]]:
        now = datetime.now(tz=UTC)
        return [
            {
                "id": "evt-demo-1",
                "title": "Product sync with Greg",
                "starts_at": (now + timedelta(hours=3)).isoformat(),
                "ends_at": (now + timedelta(hours=4)).isoformat(),
                "attendees": [
                    {"email": "greg@example.com", "name": "Greg"},
                    {"email": user_email, "name": "You"},
                ],
                "timezone": timezone_name,
            }
        ]


class GmailClient:
    """Stub-friendly connector; replace with Gmail API calls in production."""

    def fetch_recent_messages(self, hours: int = 1) -> list[dict[str, Any]]:
        now = datetime.now(tz=UTC).isoformat()
        return [
            {
                "id": "msg-demo-1",
                "thread_id": "th-demo-1",
                "sender": "greg@example.com",
                "subject": "Need final numbers today",
                "body": "Hi, this is urgent. Can you send the final forecast ASAP?",
                "received_at": now,
            },
            {
                "id": "msg-demo-2",
                "thread_id": "th-demo-2",
                "sender": "newsletter@updates.io",
                "subject": "Weekly newsletter",
                "body": "Top updates of the week",
                "received_at": now,
            },
        ]

    def search_threads_for_attendees(self, attendee_emails: list[str]) -> list[dict[str, Any]]:
        return [
            {
                "thread_id": "th-demo-1",
                "subject": "Need final numbers today",
                "participants": attendee_emails,
                "snippet": "Urgent follow-up needed before meeting",
            }
        ]
