"""Evaluation result dataclass."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class EvaluationResult:
    """Result of evaluating a single candidate on train data only."""

    factor_id: str
    train_metrics: dict[str, float] = field(default_factory=dict)
    status: str = "ok"
    error: str | None = None
    warnings: list[str] = field(default_factory=list)
    diagnostics: dict[str, Any] = field(default_factory=dict)
    evaluated_at: str | None = None

    def __post_init__(self):
        if self.evaluated_at is None:
            self.evaluated_at = datetime.now(timezone.utc).isoformat()

    def is_valid(self) -> bool:
        """Return True if evaluation succeeded."""
        return self.status == "ok" and self.error is None

    def primary_score(self, metric_name: str) -> float | None:
        """Get a primary score from train_metrics."""
        return self.train_metrics.get(metric_name)

    def to_candidate_update(self) -> dict[str, Any]:
        """Return dict for updating candidate. Only train metrics."""
        return {
            "train_metrics": dict(self.train_metrics),
            "evaluation_status": self.status,
            "evaluation_error": self.error,
            "evaluation_diagnostics": dict(self.diagnostics),
        }
