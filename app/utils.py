from __future__ import annotations

from datetime import UTC, datetime
from zoneinfo import ZoneInfo


def utc_now() -> datetime:
    return datetime.now(tz=UTC)


def local_now(timezone_name: str) -> datetime:
    return datetime.now(tz=ZoneInfo(timezone_name))


def parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value)
