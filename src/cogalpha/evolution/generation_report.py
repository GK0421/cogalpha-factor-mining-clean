"""Generation report for run results."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from cogalpha.evolution.evolution_result import EvolutionResult


@dataclass
class GenerationRunResult:
    """Result of running multiple generations."""

    generations: list[EvolutionResult] = field(default_factory=list)
    final_elite: list[Any] = field(default_factory=list)
    best_factor: Any | None = None
    best_train_metrics: dict[str, float] = field(default_factory=dict)
    run_diagnostics: dict[str, Any] = field(default_factory=dict)
    audit_trail: list[dict[str, Any]] = field(default_factory=list)
    config_snapshot: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize summary to dict."""
        return {
            "generation_count": len(self.generations),
            "final_elite_count": len(self.final_elite),
            "best_factor_id": getattr(self.best_factor, "factor_id", None) if self.best_factor else None,
            "best_train_metrics": dict(self.best_train_metrics),
            "run_diagnostics": dict(self.run_diagnostics),
            "audit_trail_count": len(self.audit_trail),
            "config_snapshot": dict(self.config_snapshot),
        }

    def summary(self) -> str:
        """Return a human-readable summary."""
        lines = [
            "# Generation Run Summary",
            f"Generations: {len(self.generations)}",
            f"Final elite count: {len(self.final_elite)}",
            f"Best factor: {getattr(self.best_factor, 'factor_id', 'N/A') if self.best_factor else 'N/A'}",
            f"Best train metrics: {self.best_train_metrics}",
            f"Audit trail entries: {len(self.audit_trail)}",
        ]
        return "\n".join(lines)
