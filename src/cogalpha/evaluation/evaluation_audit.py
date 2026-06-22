"""Evaluation audit for tracking evaluation runs."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class EvaluationAudit:
    """Audit trail for a single evaluation batch."""

    generation_id: int
    evaluator_name: str
    candidate_count: int = 0
    evaluated_count: int = 0
    valid_count: int = 0
    invalid_count: int = 0
    metric_names: list[str] = field(default_factory=list)
    ignored_fields: list[str] = field(default_factory=list)
    seed: int | None = None
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dict. No test metrics."""
        return {
            "generation_id": self.generation_id,
            "evaluator_name": self.evaluator_name,
            "candidate_count": self.candidate_count,
            "evaluated_count": self.evaluated_count,
            "valid_count": self.valid_count,
            "invalid_count": self.invalid_count,
            "metric_names": self.metric_names,
            "ignored_fields": self.ignored_fields,
            "seed": self.seed,
            "warnings": self.warnings,
            "errors": self.errors,
            "timestamp": self.timestamp,
        }

    def to_json(self) -> str:
        """Serialize to JSON string."""
        import json
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)
