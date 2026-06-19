"""Evolution result container for one generation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from cogalpha.factors.object import FactorObject
from cogalpha.evolution.generation_state import GenerationState


@dataclass
class EvolutionResult:
    """Result of running one generation through the evolution loop.

    Contains ranked candidates, elite factors, selected parents,
    generation state, and diagnostics.
    """

    ranked_candidates: list[FactorObject] = field(default_factory=list)
    elite_factors: list[FactorObject] = field(default_factory=list)
    selected_parents: list[FactorObject] = field(default_factory=list)
    generation_state: GenerationState = field(default_factory=lambda: GenerationState(generation_id=0))
    diagnostics: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Serialize summary to dictionary (factor IDs only for factors)."""
        return {
            "ranked_candidate_ids": [f.factor_id for f in self.ranked_candidates],
            "elite_factor_ids": [f.factor_id for f in self.elite_factors],
            "selected_parent_ids": [f.factor_id for f in self.selected_parents],
            "generation_state": self.generation_state.to_dict(),
            "diagnostics": self.diagnostics,
        }
