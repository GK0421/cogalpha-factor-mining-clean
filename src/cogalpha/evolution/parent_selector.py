"""Parent selection strategies for evolution.

All selections are based on train metrics only.
Test-period metrics are never used for parent selection.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Optional

from cogalpha.factors.object import FactorObject


@dataclass
class ParentSelectorConfig:
    """Configuration for parent selection."""

    strategy: str = "diversity_aware"  # top_k | tournament | weighted_random | diversity_aware
    parent_pool_size: int = 4
    tournament_size: int = 3
    diversity_weight: float = 0.3
    seed: Optional[int] = None


class ParentSelector:
    """Select parent factors for mutation and crossover.

    Default strategy: 70% from high-score factors, 30% from diverse factors.
    Never uses test metrics.
    """

    def __init__(
        self,
        strategy: str = "diversity_aware",
        tournament_size: int = 3,
        diversity_weight: float = 0.3,
        seed: Optional[int] = None,
    ):
        self.strategy = strategy
        self.tournament_size = tournament_size
        self.diversity_weight = diversity_weight
        self._rng = random.Random(seed)

    @classmethod
    def from_config(cls, config: ParentSelectorConfig) -> "ParentSelector":
        """Create from ParentSelectorConfig."""
        return cls(
            strategy=config.strategy,
            tournament_size=config.tournament_size,
            diversity_weight=config.diversity_weight,
            seed=config.seed,
        )

    def _valid_candidates(self, factors: list[FactorObject]) -> list[FactorObject]:
        """Filter out invalid and leakage factors."""
        return [f for f in factors if f.is_valid() and f.leakage_status not in ("failed", "suspected")]

    def select_top_k(self, factors: list[FactorObject], pool_size: int) -> list[FactorObject]:
        """Select top k by rank_score."""
        valid = self._valid_candidates(factors)
        if not valid:
            return []
        sorted_by_score = sorted(valid, key=lambda x: x.rank_score, reverse=True)
        return sorted_by_score[:pool_size]

    def select_tournament(self, factors: list[FactorObject], pool_size: int) -> list[FactorObject]:
        """Tournament selection: randomly sample groups, pick best from each."""
        valid = self._valid_candidates(factors)
        if not valid:
            return []
        selected = []
        for _ in range(pool_size):
            if len(valid) < self.tournament_size:
                tournament = valid
            else:
                tournament = self._rng.sample(valid, self.tournament_size)
            winner = max(tournament, key=lambda x: x.rank_score)
            selected.append(winner)
        return selected

    def select_weighted_random(self, factors: list[FactorObject], pool_size: int) -> list[FactorObject]:
        """Weighted random selection by rank_score."""
        valid = self._valid_candidates(factors)
        if not valid:
            return []
        # Ensure non-negative weights
        weights = [max(0.0, f.rank_score) + 1e-6 for f in valid]
        total = sum(weights)
        if total == 0:
            # uniform if all weights zero
            if len(valid) <= pool_size:
                return list(valid)
            return self._rng.sample(valid, pool_size)
        selected = []
        candidates = list(valid)
        candidate_weights = list(weights)
        for _ in range(min(pool_size, len(candidates))):
            total = sum(candidate_weights)
            if total == 0:
                break
            pick = self._rng.choices(candidates, weights=candidate_weights, k=1)[0]
            idx = candidates.index(pick)
            selected.append(pick)
            candidates.pop(idx)
            candidate_weights.pop(idx)
        return selected

    def select_diversity_aware(self, factors: list[FactorObject], pool_size: int) -> list[FactorObject]:
        """Default: 70% high score, 30% diverse (different similarity groups)."""
        valid = self._valid_candidates(factors)
        if not valid:
            return []

        high_score_count = int(pool_size * (1 - self.diversity_weight))
        diverse_count = pool_size - high_score_count

        # High score portion: top by rank_score
        sorted_by_score = sorted(valid, key=lambda x: x.rank_score, reverse=True)
        high_score_pool = sorted_by_score[:high_score_count]

        # Diverse portion: pick from different similarity groups
        remaining = [f for f in valid if f not in high_score_pool]
        groups = {}
        for f in remaining:
            g = f.similarity_group
            groups.setdefault(g, []).append(f)

        # Pick highest scorer from each group until we reach diverse_count
        diverse_pool = []
        for group_factors in sorted(groups.values(), key=lambda xs: max(x.rank_score for x in xs), reverse=True):
            if len(diverse_pool) >= diverse_count:
                break
            best_in_group = max(group_factors, key=lambda x: x.rank_score)
            diverse_pool.append(best_in_group)

        # If not enough diverse candidates, fill with remaining high score
        combined = high_score_pool + diverse_pool
        if len(combined) < pool_size:
            for f in sorted_by_score:
                if f not in combined:
                    combined.append(f)
                if len(combined) >= pool_size:
                    break

        return combined[:pool_size]

    def select(self, factors: list[FactorObject], pool_size: Optional[int] = None) -> list[FactorObject]:
        """Select parent pool based on configured strategy."""
        size = pool_size if pool_size is not None else 4
        if self.strategy == "top_k":
            return self.select_top_k(factors, size)
        elif self.strategy == "tournament":
            return self.select_tournament(factors, size)
        elif self.strategy == "weighted_random":
            return self.select_weighted_random(factors, size)
        elif self.strategy == "diversity_aware":
            return self.select_diversity_aware(factors, size)
        else:
            raise ValueError(f"Unknown strategy: {self.strategy}")
