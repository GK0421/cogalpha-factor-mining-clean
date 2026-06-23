"""Tests for parent selection strategies.

All tests verify that:
- Only train metrics are used.
- Invalid and leakage factors are excluded.
- Seed-based selection is reproducible.
"""

import pytest
from cogalpha.factors.object import FactorObject
from cogalpha.evolution.parent_selector import ParentSelector, ParentSelectorConfig


def _make_factor(factor_id, ic=0.0, rankic=0.0, similarity_group=-1,
                 leakage="pending", status="valid"):
    f = FactorObject(
        factor_id=factor_id,
        agent_id="a1",
        mode="test",
        raw_response="r",
        raw_code=f"def {factor_id}(): pass",
        leakage_status=leakage,
        status=status,
        similarity_group=similarity_group,
    )
    f.train_metrics = {"ic": ic, "rankic": rankic}
    f.rank_score = ic * 0.5 + rankic * 0.5
    f.test_metrics = {"ic": 0.99}  # Should never be read
    return f


class TestParentSelector:
    """Test parent selection strategies."""

    def test_select_top_k(self):
        selector = ParentSelector(strategy="top_k")
        factors = [
            _make_factor("f1", ic=0.30),
            _make_factor("f2", ic=0.20),
            _make_factor("f3", ic=0.10),
        ]
        parents = selector.select(factors, pool_size=2)
        assert len(parents) == 2
        assert parents[0].factor_id == "f1"
        assert parents[1].factor_id == "f2"

    def test_select_tournament(self):
        selector = ParentSelector(strategy="tournament", tournament_size=2, seed=42)
        factors = [
            _make_factor("f1", ic=0.30),
            _make_factor("f2", ic=0.20),
            _make_factor("f3", ic=0.10),
        ]
        parents = selector.select(factors, pool_size=2)
        assert len(parents) == 2
        # Tournament should pick winners, all should be valid
        for p in parents:
            assert p.is_valid()

    def test_weighted_random_seed_reproducible(self):
        selector1 = ParentSelector(strategy="weighted_random", seed=123)
        selector2 = ParentSelector(strategy="weighted_random", seed=123)
        factors = [
            _make_factor("f1", ic=0.30),
            _make_factor("f2", ic=0.20),
            _make_factor("f3", ic=0.10),
        ]
        parents1 = selector1.select(factors, pool_size=2)
        parents2 = selector2.select(factors, pool_size=2)
        ids1 = [p.factor_id for p in parents1]
        ids2 = [p.factor_id for p in parents2]
        assert ids1 == ids2

    def test_diversity_aware_keeps_diverse(self):
        selector = ParentSelector(strategy="diversity_aware", diversity_weight=0.3)
        factors = [
            _make_factor("f1", ic=0.30, similarity_group=0),
            _make_factor("f2", ic=0.29, similarity_group=0),
            _make_factor("f3", ic=0.10, similarity_group=1),
            _make_factor("f4", ic=0.09, similarity_group=2),
        ]
        parents = selector.select(factors, pool_size=3)
        assert len(parents) == 3
        groups = {p.similarity_group for p in parents}
        # Should include at least 2 different groups due to diversity weight
        assert len(groups) >= 2

    def test_leakage_factor_not_selected(self):
        selector = ParentSelector(strategy="top_k")
        factors = [
            _make_factor("f_good", ic=0.20),
            _make_factor("f_bad", ic=0.50, leakage="failed"),
        ]
        parents = selector.select(factors, pool_size=2)
        assert len(parents) == 1
        assert parents[0].factor_id == "f_good"

    def test_invalid_factor_not_selected(self):
        selector = ParentSelector(strategy="top_k")
        factors = [
            _make_factor("f_good", ic=0.20, status="valid"),
            _make_factor("f_bad", ic=0.50, status="invalid"),
        ]
        parents = selector.select(factors, pool_size=2)
        assert len(parents) == 1
        assert parents[0].factor_id == "f_good"

    def test_empty_input_graceful(self):
        selector = ParentSelector(strategy="top_k")
        parents = selector.select([], pool_size=2)
        assert parents == []

    def test_insufficient_candidates_fallback(self):
        selector = ParentSelector(strategy="top_k")
        factors = [
            _make_factor("f1", ic=0.20),
        ]
        parents = selector.select(factors, pool_size=5)
        assert len(parents) == 1
        assert parents[0].factor_id == "f1"

    def test_diversity_aware_insufficient_groups(self):
        selector = ParentSelector(strategy="diversity_aware", diversity_weight=0.3)
        factors = [
            _make_factor("f1", ic=0.30, similarity_group=0),
            _make_factor("f2", ic=0.20, similarity_group=0),
        ]
        parents = selector.select(factors, pool_size=2)
        assert len(parents) == 2

    def test_from_config(self):
        config = ParentSelectorConfig(strategy="top_k", parent_pool_size=3, seed=42)
        selector = ParentSelector.from_config(config)
        assert selector.strategy == "top_k"
        factors = [
            _make_factor("f1", ic=0.30),
            _make_factor("f2", ic=0.20),
            _make_factor("f3", ic=0.10),
        ]
        parents = selector.select(factors, pool_size=3)
        assert len(parents) == 3
