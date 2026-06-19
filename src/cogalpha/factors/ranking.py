"""Factor ranking and fitness scoring.

All scores are computed from train-period metrics only.
Test-period metrics are never used for selection or ranking.
"""

from __future__ import annotations

import math
from typing import Callable, Optional

from cogalpha.factors.object import FactorObject


DEFAULT_WEIGHTS = {
    "mean_ic": 0.35,
    "rank_ic": 0.25,
    "icir": 0.15,
    "long_short_return": 0.10,
    "stability": 0.10,
    "coverage": 0.05,
}

DEFAULT_PENALTIES = {
    "turnover": 0.20,
    "leakage": 0.30,
    "missing": 0.20,
    "complexity": 0.15,
}


class FactorRanker:
    """Compute configurable composite scores for factors using train metrics only."""

    def __init__(
        self,
        weights: Optional[dict] = None,
        penalties: Optional[dict] = None,
        min_coverage: float = 0.5,
        max_missing_rate: float = 0.3,
        max_complexity_score: float = 100.0,
        score_clip: tuple[float, float] = (0.0, 1.0),
    ):
        self.weights = weights or dict(DEFAULT_WEIGHTS)
        self.penalties = penalties or dict(DEFAULT_PENALTIES)
        self.min_coverage = min_coverage
        self.max_missing_rate = max_missing_rate
        self.max_complexity_score = max_complexity_score
        self.score_clip = score_clip

    def _normalize(self, value: float, ref_values: list[float]) -> float:
        """Min-max normalize a value against a reference distribution."""
        if not ref_values or math.isnan(value):
            return 0.0
        min_v = min(ref_values)
        max_v = max(ref_values)
        if max_v == min_v:
            return 0.5
        return (value - min_v) / (max_v - min_v)

    def _compute_component_scores(self, factors: list[FactorObject]) -> dict[str, list[float]]:
        """Extract and normalize raw metrics across factors."""
        mean_ic = [f.train_metrics.get("ic", 0.0) for f in factors]
        rank_ic = [f.train_metrics.get("rankic", 0.0) for f in factors]
        icir = [f.train_metrics.get("icir", 0.0) for f in factors]
        long_short = [f.train_metrics.get("long_short_return", 0.0) for f in factors]

        # Stability = consistency of IC over time (use rankicir as proxy if available)
        stability = [f.train_metrics.get("rankicir", 0.0) for f in factors]
        coverage = [f.train_metrics.get("coverage", 1.0) for f in factors]

        return {
            "mean_ic": mean_ic,
            "rank_ic": rank_ic,
            "icir": icir,
            "long_short_return": long_short,
            "stability": stability,
            "coverage": coverage,
        }

    def compute_score(self, factor: FactorObject, ref_factors: Optional[list[FactorObject]] = None) -> float:
        """Compute composite score for a single factor.

        Returns 0.0 if the factor fails hard filters (coverage, missing, leakage).
        """
        # Hard filters
        if factor.leakage_status in ("failed", "suspected"):
            return 0.0

        coverage = factor.train_metrics.get("coverage", 1.0)
        if coverage < self.min_coverage:
            return 0.0

        missing_rate = factor.train_metrics.get("missing_rate", 0.0)
        if missing_rate > self.max_missing_rate:
            return 0.0

        complexity = factor.train_metrics.get("complexity_score", 0.0)
        if complexity > self.max_complexity_score:
            return 0.0

        refs = ref_factors or [factor]
        comps = self._compute_component_scores(refs)

        score = 0.0
        for key, weight in self.weights.items():
            raw = factor.train_metrics.get(key, 0.0)
            if key == "coverage":
                norm = raw  # already 0-1
            else:
                norm = self._normalize(raw, comps.get(key, [raw]))
            score += weight * norm

        # Penalties
        turnover = factor.train_metrics.get("turnover", 0.0)
        score -= self.penalties.get("turnover", 0.0) * min(turnover, 1.0)

        if factor.leakage_status == "suspected":
            score -= self.penalties.get("leakage", 0.0)

        score -= self.penalties.get("missing", 0.0) * min(missing_rate, 1.0)
        score -= self.penalties.get("complexity", 0.0) * min(complexity / max(self.max_complexity_score, 1.0), 1.0)

        score = max(self.score_clip[0], min(self.score_clip[1], score))
        return round(score, 6)

    def rank(self, factors: list[FactorObject]) -> list[FactorObject]:
        """Rank factors by composite score (descending). Mutates rank_score in place."""
        if not factors:
            return []
        for f in factors:
            f.rank_score = self.compute_score(f, factors)
        sorted_factors = sorted(factors, key=lambda x: x.rank_score, reverse=True)
        return sorted_factors

    def get_top_k(self, factors: list[FactorObject], k: int) -> list[FactorObject]:
        """Return top k factors by rank_score."""
        ranked = self.rank(factors)
        return ranked[:k]


def compute_rank_scores(factors: list[FactorObject], **kwargs) -> list[FactorObject]:
    """Convenience function: rank a list of factors."""
    ranker = FactorRanker(**kwargs)
    return ranker.rank(factors)
