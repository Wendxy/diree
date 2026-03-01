from __future__ import annotations

import hashlib
import math
import os
import random
from collections import Counter
from typing import Any


class AIClient:
    def __init__(self, api_key: str = "") -> None:
        self.api_key = api_key or os.getenv("OPENAI_API_KEY", "")

    def classify_urgency(self, subject: str, body: str, sender: str, examples: list[dict[str, Any]]) -> dict:
        """Heuristic baseline with deterministic scoring for local-first v1."""
        text = f"{subject}\n{body}".lower()
        urgent_terms = ["urgent", "asap", "immediately", "critical", "today", "deadline", "blocked"]
        score = 0.2
        for term in urgent_terms:
            if term in text:
                score += 0.12

        if sender.endswith("@vip.com"):
            score += 0.15

        if examples:
            urgent_rate = sum(1 for x in examples if x.get("label") == "urgent") / len(examples)
            score = (score * 0.8) + (urgent_rate * 0.2)

        score = max(0.0, min(1.0, score))
        label = "urgent" if score >= 0.55 else "not_urgent"
        reason = "Matched urgency keywords and sender/thread context"
        return {"label": label, "score": round(score, 3), "reason": reason}

    def extract_action_items(self, text: str) -> list[dict[str, Any]]:
        lines = [x.strip() for x in text.splitlines() if x.strip()]
        out: list[dict[str, Any]] = []
        patterns = ["i will", "please", "can you", "follow up", "need to"]
        for idx, line in enumerate(lines):
            lower = line.lower()
            if any(p in lower for p in patterns):
                out.append(
                    {
                        "title": line[:120],
                        "status": "pending",
                        "source_line": idx,
                    }
                )
        return out

    def summarize(self, text: str, max_items: int = 5) -> list[str]:
        sentences = [x.strip() for x in text.replace("\n", " ").split(".") if x.strip()]
        return sentences[:max_items]

    def extract_entities(self, text: str) -> dict[str, list[str]]:
        tokens = [tok.strip(".,:;!?") for tok in text.split()]
        people = [tok for tok in tokens if tok.istitle() and len(tok) > 2][:8]
        counts = Counter(tok.lower() for tok in tokens if len(tok) > 4)
        concepts = [k for k, _ in counts.most_common(8)]
        companies = [tok for tok in tokens if tok.endswith(("Inc", "Ltd", "Corp", "LLC"))][:6]
        return {
            "people": sorted(set(people)),
            "companies": sorted(set(companies)),
            "concepts": concepts,
        }

    def embedding(self, text: str, dims: int = 96) -> list[float]:
        """Deterministic local embedding fallback for app-side similarity."""
        seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest(), 16) % (2**32)
        random.seed(seed)
        vec = [random.uniform(-1, 1) for _ in range(dims)]
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [x / norm for x in vec]


def cosine_similarity(v1: list[float], v2: list[float]) -> float:
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    return sum(a * b for a, b in zip(v1, v2))
