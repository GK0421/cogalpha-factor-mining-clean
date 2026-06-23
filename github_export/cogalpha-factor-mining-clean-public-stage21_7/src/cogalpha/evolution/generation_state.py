"""Generation state dataclass for tracking one evolution generation."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class GenerationState:
    """Immutable-style record of one generation's execution state.

    Contains only audit fields — no test metrics.
    """

    generation_id: int
    candidate_count: int = 0
    ranked_count: int = 0
    elite_count: int = 0
    selected_parent_count: int = 0
    seed: int = 42
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    config_snapshot: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "generation_id": self.generation_id,
            "candidate_count": self.candidate_count,
            "ranked_count": self.ranked_count,
            "elite_count": self.elite_count,
            "selected_parent_count": self.selected_parent_count,
            "seed": self.seed,
            "timestamp": self.timestamp.isoformat(),
            "config_snapshot": self.config_snapshot,
            "warnings": self.warnings,
            "errors": self.errors,
        }
