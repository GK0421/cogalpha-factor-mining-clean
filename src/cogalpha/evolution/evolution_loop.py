"""Evolution loop orchestrator.

The EvolutionLoop wires together:
  - FactorRanker (train-only scoring)
  - ElitePool (cross-generation elite retention)
  - ParentSelector (seed-reproducible selection)
  - OffspringGenerator (optional mutation/crossover)

It NEVER reads test_metrics.  All decisions are based on train_metrics or
rank_score only.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Optional

from cogalpha.factors.object import FactorObject
from cogalpha.factors.ranking import FactorRanker, ScoringConfig
from cogalpha.evolution.elite_pool import ElitePool, ElitePoolConfig
from cogalpha.evolution.parent_selector import ParentSelector, ParentSelectorConfig
from cogalpha.evolution.generation_state import GenerationState
from cogalpha.evolution.evolution_result import EvolutionResult
from cogalpha.evolution.factor_genome import FactorGenome
from cogalpha.evolution.offspring_generator import OffspringGenerator, OffspringGenerationConfig


@dataclass
class EvolutionLoopConfig:
    """Configuration for the evolution loop."""

    elite_size: int = 5
    parent_count: int = 4
    ranking_metric: str = "rank_score"  # computed by FactorRanker
    parent_selection_strategy: str = "diversity_aware"
    seed: int = 42
    maximize: bool = True  # if False, lower rank_score is better
    tie_breaker: str = "factor_id"  # factor_id | random
    scoring_config: Optional[ScoringConfig] = None
    elite_pool_config: Optional[ElitePoolConfig] = None
    parent_selector_config: Optional[ParentSelectorConfig] = None
    # Stage 3.4: offspring generation (default disabled for backward compatibility)
    enable_offspring_generation: bool = False
    offspring_count: int = 10
    mutation_rate: float = 0.7
    crossover_rate: float = 0.3
    max_offspring_per_parent: int = 3
    max_offspring_total: int = 20
    variable_pool: list[str] = None
    constant_pool: list[float] = None

    def __post_init__(self):
        if self.variable_pool is None:
            self.variable_pool = ["size", "lev", "roa", "growth", "turnover", "bm", "tobin_q", "momentum", "volatility"]
        if self.constant_pool is None:
            self.constant_pool = [-2.0, -1.0, -0.5, 0.5, 1.0, 2.0]


class EvolutionLoop:
    """Orchestrate one or more generations of factor evolution.

    Rules:
    - Only train_metrics are used for scoring, elite selection, and parent selection.
    - test_metrics, if present, are explicitly ignored.
    - The same seed + same candidates + same train_metrics yields the same result.
    """

    def __init__(self, config: Optional[EvolutionLoopConfig] = None):
        self.config = config or EvolutionLoopConfig()
        self._ranker = FactorRanker.from_config(self.config.scoring_config) if self.config.scoring_config else FactorRanker()
        self._elite_pool = ElitePool.from_config(self.config.elite_pool_config) if self.config.elite_pool_config else ElitePool(top_k=self.config.elite_size)
        self._parent_selector = ParentSelector.from_config(self.config.parent_selector_config) if self.config.parent_selector_config else ParentSelector(
            strategy=self.config.parent_selection_strategy,
            seed=self.config.seed,
        )
        # Track generation count for multi-generation runs
        self._generation_counter = 0

    def _sanitize_candidates(self, candidates: list[FactorObject]) -> list[FactorObject]:
        """Return shallow copies with test_metrics explicitly cleared."""
        sanitized = []
        for f in candidates:
            # Shallow copy to avoid mutating the caller's objects
            c = copy.copy(f)
            c.test_metrics = {}
            sanitized.append(c)
        return sanitized

    def _rank(self, candidates: list[FactorObject]) -> list[FactorObject]:
        """Rank candidates using train_metrics only."""
        ranked = self._ranker.rank(candidates)
        if not self.config.maximize:
            # Reverse for minimization
            ranked = list(reversed(ranked))
        return ranked

    def _update_elite(self, candidates: list[FactorObject]) -> list[FactorObject]:
        """Update elite pool and return current elites."""
        self._elite_pool.update(candidates)
        return self._elite_pool.get_elites()

    def _select_parents(self, candidates: list[FactorObject]) -> list[FactorObject]:
        """Select parents from candidates."""
        return self._parent_selector.select(candidates, pool_size=self.config.parent_count)

    def _generate_offspring(self, parents: list[FactorObject], generation_id: int) -> tuple[list[FactorGenome], dict[str, Any]]:
        """Generate offspring from selected parents.

        Returns (offspring_genomes, diagnostics).
        """
        if not self.config.enable_offspring_generation:
            return [], {}

        # Convert parents to genomes, stripping test_metrics
        parent_genomes = []
        for p in parents:
            g = FactorGenome.from_factor(p)
            parent_genomes.append(g)

        off_config = OffspringGenerationConfig(
            mutation_rate=self.config.mutation_rate,
            crossover_rate=self.config.crossover_rate,
            max_offspring_per_parent=self.config.max_offspring_per_parent,
            max_offspring_total=self.config.max_offspring_total,
            variable_pool=self.config.variable_pool,
            constant_pool=self.config.constant_pool,
            seed=self.config.seed,
        )
        generator = OffspringGenerator(off_config)
        result = generator.generate(
            parents=parent_genomes,
            generation_id=generation_id,
        )
        return result.offspring, result.diagnostics

    def _build_diagnostics(
        self,
        candidates: list[FactorObject],
        ranked: list[FactorObject],
        elites: list[FactorObject],
        parents: list[FactorObject],
        warnings: list[str],
        errors: list[str],
    ) -> dict:
        """Build diagnostics dict for audit."""
        valid_count = len([f for f in candidates if f.is_valid()])
        invalid_count = len(candidates) - valid_count
        skipped = []
        for f in candidates:
            if not f.is_valid():
                reason = f"invalid status={f.status}"
                if f.leakage_status in ("failed", "suspected"):
                    reason = f"leakage_status={f.leakage_status}"
                skipped.append({"factor_id": f.factor_id, "reason": reason})

        return {
            "ranking_metric": self.config.ranking_metric,
            "number_of_valid_candidates": valid_count,
            "number_of_invalid_candidates": invalid_count,
            "elite_ids": [f.factor_id for f in elites],
            "selected_parent_ids": [f.factor_id for f in parents],
            "ignored_fields": ["test_metrics"],
            "skipped_candidates": skipped,
            "warnings": warnings,
            "errors": errors,
        }

    def run_single_generation(
        self,
        candidates: list[FactorObject],
        generation_id: Optional[int] = None,
    ) -> EvolutionResult:
        """Run a single generation through the evolution loop.

        Args:
            candidates: List of FactorObject instances.
            generation_id: Optional generation ID.  Auto-increments if None.

        Returns:
            EvolutionResult with ranked candidates, elites, parents, state, diagnostics.
        """
        if generation_id is None:
            generation_id = self._generation_counter
            self._generation_counter += 1

        warnings: list[str] = []
        errors: list[str] = []

        # 1. Sanitize — strip test_metrics
        sanitized = self._sanitize_candidates(candidates)

        # 2. Handle empty input
        if not sanitized:
            warnings.append("No candidates provided.")
            state = GenerationState(
                generation_id=generation_id,
                candidate_count=0,
                ranked_count=0,
                elite_count=0,
                selected_parent_count=0,
                seed=self.config.seed,
                config_snapshot=self.config.__dict__,
                warnings=warnings,
                errors=errors,
            )
            return EvolutionResult(
                ranked_candidates=[],
                elite_factors=[],
                selected_parents=[],
                generation_state=state,
                diagnostics=self._build_diagnostics([], [], [], [], warnings, errors),
                offspring_candidates=[],
                offspring_diagnostics={},
            )

        # 3. Rank candidates
        ranked = self._rank(sanitized)

        # 4. Update elite pool
        elites = self._update_elite(ranked)

        # 5. Select parents
        parents = self._select_parents(ranked)

        # 6. Generate offspring (optional, default disabled)
        offspring, offspring_diag = self._generate_offspring(parents, generation_id)

        # 7. Build generation state
        state = GenerationState(
            generation_id=generation_id,
            candidate_count=len(sanitized),
            ranked_count=len(ranked),
            elite_count=len(elites),
            selected_parent_count=len(parents),
            seed=self.config.seed,
            config_snapshot=self.config.__dict__,
            warnings=warnings,
            errors=errors,
        )

        # 8. Build diagnostics
        diagnostics = self._build_diagnostics(sanitized, ranked, elites, parents, warnings, errors)

        return EvolutionResult(
            ranked_candidates=ranked,
            elite_factors=elites,
            selected_parents=parents,
            generation_state=state,
            diagnostics=diagnostics,
            offspring_candidates=offspring,
            offspring_diagnostics=offspring_diag,
        )

    def run(
        self,
        candidates: list[FactorObject],
        generations: int = 1,
    ) -> list[EvolutionResult]:
        """Run multiple generations.

        Each generation reuses the same elite pool (cross-generation retention).
        """
        results = []
        current_candidates = list(candidates)
        for _ in range(generations):
            result = self.run_single_generation(current_candidates)
            results.append(result)
            # For multi-generation, next generation candidates could be mutated
            # For the minimal orchestrator, we just reuse the same pool
        return results

    def reset(self) -> None:
        """Reset generation counter and elite pool for a fresh run."""
        self._generation_counter = 0
        self._elite_pool = ElitePool.from_config(self.config.elite_pool_config) if self.config.elite_pool_config else ElitePool(top_k=self.config.elite_size)
