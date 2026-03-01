from __future__ import annotations

import os
from typing import Any

from google.cloud import firestore

from app.config import Settings
from app.repositories.base import Repository


class FirestoreRepository(Repository):
    def __init__(self, settings: Settings) -> None:
        if settings.firestore_use_emulator:
            os.environ["FIRESTORE_EMULATOR_HOST"] = settings.firestore_emulator_host

        self._client = firestore.Client(project=settings.firestore_project_id)

    def put(self, collection: str, doc_id: str, data: dict[str, Any]) -> None:
        payload = dict(data)
        payload["id"] = doc_id
        self._client.collection(collection).document(doc_id).set(payload)

    def add(self, collection: str, data: dict[str, Any], doc_id: str | None = None) -> str:
        payload = dict(data)
        if doc_id:
            self.put(collection, doc_id, payload)
            return doc_id

        doc_ref = self._client.collection(collection).document()
        payload["id"] = doc_ref.id
        doc_ref.set(payload)
        return doc_ref.id

    def get(self, collection: str, doc_id: str) -> dict[str, Any] | None:
        snap = self._client.collection(collection).document(doc_id).get()
        if not snap.exists:
            return None
        return snap.to_dict()

    def list(self, collection: str) -> list[dict[str, Any]]:
        docs = self._client.collection(collection).stream()
        return [d.to_dict() for d in docs]

    def delete(self, collection: str, doc_id: str) -> None:
        self._client.collection(collection).document(doc_id).delete()

    def filter_equal(self, collection: str, field: str, value: Any) -> list[dict[str, Any]]:
        q = self._client.collection(collection).where(field, "==", value).stream()
        return [d.to_dict() for d in q]

    def filter_range(
        self,
        collection: str,
        field: str,
        start: Any | None = None,
        end: Any | None = None,
    ) -> list[dict[str, Any]]:
        query = self._client.collection(collection)
        if start is not None:
            query = query.where(field, ">=", start)
        if end is not None:
            query = query.where(field, "<=", end)
        return [doc.to_dict() for doc in query.stream()]
