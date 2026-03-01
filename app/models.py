from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class DailySummary(BaseModel):
    date: str
    generated_at: datetime
    events: list[dict] = Field(default_factory=list)
    action_items: list[dict] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)


class UrgentFeedbackIn(BaseModel):
    message_id: str
    label: Literal["urgent", "not_urgent"]
    note: str | None = None


class NoiseSenderIn(BaseModel):
    sender: str
    reason: str | None = None


class HealthEntryIn(BaseModel):
    entry_type: Literal["food", "drink", "symptom", "note"]
    text: str = Field(min_length=1)
    severity: int | None = None
    meal_time: str | None = None

    @model_validator(mode="after")
    def validate_severity(self):
        if self.entry_type == "symptom":
            if self.severity is None:
                raise ValueError("severity is required for symptom entries")
            if self.severity < 1 or self.severity > 5:
                raise ValueError("severity must be between 1 and 5")
        return self


class WorkoutEntryIn(BaseModel):
    entry_type: Literal["exercise", "set", "rep", "weight"]
    session_id: str
    exercise: str | None = None
    set_index: int | None = None
    reps: int | None = None
    weight_kg: float | None = None
    note: str | None = None


class IngestURLIn(BaseModel):
    url: str
    topic: str | None = None


class IngestPDFIn(BaseModel):
    url: str | None = None
    text: str | None = None
    title: str | None = None
    topic: str | None = None


class IngestYouTubeIn(BaseModel):
    video_url: str
    transcript: str | None = None
    topic: str | None = None


class IngestXThreadIn(BaseModel):
    thread_url: str
    topic: str | None = None


class KnowledgeQueryIn(BaseModel):
    query: str
    limit: int = 5


class KnowledgeExploreIn(BaseModel):
    topic: str
    limit: int = 12


class GenericResult(BaseModel):
    status: Literal["ok"] = "ok"
    data: dict
