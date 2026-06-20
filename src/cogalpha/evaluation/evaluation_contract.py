"""Evaluation contract enforcing train-only metrics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class EvaluationContract:
    """Contract that enforces train-only evaluation.

    Rejects test metrics, holdout metrics, and any forbidden fields.
    """

    mode: str = "train_only"
    allowed_metric_prefixes: tuple[str, ...] = ("train_",)
    forbidden_fields: tuple[str, ...] = (
        "test_metrics",
        "test_score",
        "holdout_metrics",
        "holdout_score",
    )
    require_deterministic: bool = True
    allow_external_io: bool = False
    allow_network: bool = False

    def validate_candidate_input(self, candidate: Any) -> None:
        """Validate candidate input. Does not mutate."""
        if candidate is None:
            raise ValueError("Candidate cannot be None")

    def validate_metrics_output(self, metrics: dict[str, Any]) -> None:
        """Validate that output metrics only contain allowed prefixes."""
        for key in metrics.keys():
            if any(key.startswith(forbidden) or key == forbidden for forbidden in self.forbidden_fields):
                raise ValueError(f"Metric key '{key}' is forbidden under train-only contract")
            # Check that metric starts with allowed prefix
            if not any(key.startswith(prefix) for prefix in self.allowed_metric_prefixes):
                # Allow some special keys
                if key not in ("status", "error", "warnings", "diagnostics", "coverage", "missing_rate", "complexity_score", "turnover"):
                    raise ValueError(f"Metric key '{key}' does not start with allowed prefix {self.allowed_metric_prefixes}")

    def sanitize_candidate(self, candidate: Any) -> Any:
        """Return a shallow copy with forbidden fields stripped."""
        import copy
        c = copy.copy(candidate)
        for field in self.forbidden_fields:
            if hasattr(c, field):
                setattr(c, field, {} if field.endswith("_metrics") else None)
        return c

    def ignored_fields(self, candidate: Any) -> list[str]:
        """Return list of forbidden fields found on candidate."""
        found = []
        for field in self.forbidden_fields:
            val = getattr(candidate, field, None)
            if val is not None and val != {}:
                found.append(field)
        return found
