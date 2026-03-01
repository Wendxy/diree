from __future__ import annotations

import uuid
from collections import defaultdict
from typing import Any

from app.repositories.base import Repository


class MemoryRepository(Repository):
    def __init__(self) -> None:
        self._data: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)

    def put(self, collection: str, doc_id: str, data: dict[str, Any]) -> None:
        payload = dict(data)
        payload["id"] = doc_id
        self._data[collection][doc_id] = payload

    def add(self, collection: str, data: dict[str, Any], doc_id: str | None = None) -> str:
        actual_id = doc_id or uuid.uuid4().hex
        self.put(collection, actual_id, data)
        return actual_id

    def get(self, collection: str, doc_id: str) -> dict[str, Any] | None:
        item = self._data[collection].get(doc_id)
        if item is None:
            return None
        return dict(item)

    def list(self, collection: str) -> list[dict[str, Any]]:
        return [dict(x) for x in self._data[collection].values()]

    def delete(self, collection: str, doc_id: str) -> None:
        self._data[collection].pop(doc_id, None)

    def filter_equal(self, collection: str, field: str, value: Any) -> list[dict[str, Any]]:
        return [dict(x) for x in self._data[collection].values() if x.get(field) == value]

    def filter_range(
        self,
        collection: str,
        field: str,
        start: Any | None = None,
        end: Any | None = None,
    ) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for row in self._data[collection].values():
            val = row.get(field)
            if val is None:
                continue
            if start is not None and val < start:
                continue
            if end is not None and val > end:
                continue
            rows.append(dict(row))
        return rows
