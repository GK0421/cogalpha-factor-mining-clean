"""Tests for factor ranking and fitness scoring.

All tests verify that:
- Only train_metrics are used for scoring.
- Test metrics are never read for ranking.
"""

import pytest
from cogalpha.factors.object import FactorObject
from cogalpha.factors.ranking import (
    FactorRanker,
    ScoringConfig,
    score_factor,
    rank_factors,
)


def _make_factor(factor_id, ic=0.0, rankic=0.0, icir=0.0, rankicir=0.0,
                 long_short=0.0, coverage=1.0, missing_rate=0.0,
                 complexity=0.0, turnover=0.0, leakage="pending",
                 test_ic=0.99):
    """Helper to create a FactorObject with train_metrics."""
    f = FactorObject(
        factor_id=factor_id,
        agent_id="a1",
        mode="test",
        raw_response="r",
        raw_code="def f(): pass",
        leakage_status=leakage,
    )
    f.train_metrics = {
        "ic": ic,
        "rankic": rankic,
        "icir": icir,
        "rankicir": rankicir,
        "long_short_return": long_short,
        "coverage": coverage,
        "missing_rate": missing_rate,
        "complexity_score": complexity,
        "turnover": turnover,
    }
    # Set a high test metric to verify it is NEVER read
    f.test_metrics = {
        "ic": test_ic,
        "rankic": test_ic,
    }
    return f


class TestFactorRanker:
    """Test FactorRanker scoring."""

    def test_high_ic_scores_higher(self):
        f1 = _make_factor("f1", ic=0.20, rankic=0.15)
        f2 = _make_factor("f2", ic=0.05, rankic=0.15)
        ranker = FactorRanker()
        s1 = ranker.compute_score(f1, [f1, f2])
        s2 = ranker.compute_score(f2, [f1, f2])
        assert s1 > s2

    def test_leakage_factor_eliminated(self):
        f = _make_factor("f_leak", ic=0.30, leakage="failed")
        ranker = FactorRanker()
        score = ranker.compute_score(f)
        assert score == 0.0

    def test_low_coverage_eliminated(self):
        f = _make_factor("f_lowcov", ic=0.30, coverage=0.1)
        ranker = FactorRanker(min_coverage=0.5)
        score = ranker.compute_score(f)
        assert score == 0.0

    def test_high_missing_rate_punished(self):
        f_low = _make_factor("f_low", ic=0.20, missing_rate=0.05)
        f_high = _make_factor("f_high", ic=0.20, missing_rate=0.50)
        ranker = FactorRanker(max_missing_rate=0.3)
        s_low = ranker.compute_score(f_low, [f_low, f_high])
        s_high = ranker.compute_score(f_high, [f_low, f_high])
        # f_low passes missing_rate filter, f_high exceeds threshold
        assert s_low > 0.0
        assert s_high == 0.0

    def test_never_reads_test_metrics(self):
        f = _make_factor("f", ic=0.10, test_ic=0.99)
        ranker = FactorRanker()
        score = ranker.compute_score(f)
        # If test_metrics were used, score would be much higher.
        # With train ic=0.10 alone, score should be well below 0.99.
        assert 0.0 <= score < 0.99

    def test_ranking_deterministic(self):
        f1 = _make_factor("f1", ic=0.20)
        f2 = _make_factor("f2", ic=0.10)
        f3 = _make_factor("f3", ic=0.30)
        ranker = FactorRanker()
        ranked1 = ranker.rank([f1, f2, f3])
        ranked2 = ranker.rank([f1, f2, f3])
        ids1 = [f.factor_id for f in ranked1]
        ids2 = [f.factor_id for f in ranked2]
        assert ids1 == ids2

    def test_score_factor_convenience(self):
        f = _make_factor("f", ic=0.15)
        score = score_factor(f)
        assert score > 0.0

    def test_rank_factors_convenience(self):
        f1 = _make_factor("f1", ic=0.20)
        f2 = _make_factor("f2", ic=0.10)
        ranked = rank_factors([f1, f2])
        assert ranked[0].factor_id == "f1"
        assert ranked[1].factor_id == "f2"

    def test_scoring_config(self):
        config = ScoringConfig(min_coverage=0.8, max_missing_rate=0.1)
        f = _make_factor("f", ic=0.20, coverage=0.6)
        ranker = FactorRanker.from_config(config)
        score = ranker.compute_score(f)
        assert score == 0.0  # coverage < 0.8

    def test_complexity_penalty(self):
        f_low = _make_factor("f_low", ic=0.20, complexity=5.0)
        f_high = _make_factor("f_high", ic=0.20, complexity=150.0)
        ranker = FactorRanker(max_complexity_score=100.0)
        s_low = ranker.compute_score(f_low, [f_low, f_high])
        s_high = ranker.compute_score(f_high, [f_low, f_high])
        assert s_low > 0.0
        assert s_high == 0.0  # complexity > 100

    def test_get_top_k(self):
        f1 = _make_factor("f1", ic=0.30)
        f2 = _make_factor("f2", ic=0.10)
        f3 = _make_factor("f3", ic=0.20)
        ranker = FactorRanker()
        top2 = ranker.get_top_k([f1, f2, f3], 2)
        assert len(top2) == 2
        assert top2[0].factor_id == "f1"
        assert top2[1].factor_id == "f3"
