from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class Repository(ABC):
    @abstractmethod
    def put(self, collection: str, doc_id: str, data: dict[str, Any]) -> None:
        raise NotImplementedError

    @abstractmethod
    def add(self, collection: str, data: dict[str, Any], doc_id: str | None = None) -> str:
        raise NotImplementedError

    @abstractmethod
    def get(self, collection: str, doc_id: str) -> dict[str, Any] | None:
        raise NotImplementedError

    @abstractmethod
    def list(self, collection: str) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def delete(self, collection: str, doc_id: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def filter_equal(self, collection: str, field: str, value: Any) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def filter_range(
        self,
        collection: str,
        field: str,
        start: Any | None = None,
        end: Any | None = None,
    ) -> list[dict[str, Any]]:
        raise NotImplementedError
