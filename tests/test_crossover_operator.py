"""Tests for CrossoverOperator.

Verify that CrossoverOperator:
- Supports expression_mix and weighted_combine.
- Is seed-reproducible.
- Never reads test_metrics.
"""

import pytest
from cogalpha.evolution.factor_genome import FactorGenome
from cogalpha.evolution.crossover_operator import CrossoverOperator, CrossoverConfig


class TestCrossoverOperator:
    """Test crossover operations."""

    def test_crossover_expression_mix(self):
        crosser = CrossoverOperator(CrossoverConfig())
        p1 = FactorGenome(factor_id="a", expression="rank(roa)")
        p2 = FactorGenome(factor_id="b", expression="zscore(size)")
        child = crosser.crossover_by_type(p1, p2, "expression_mix")
        assert child is not None
        assert "rank(roa)" in child.expression
        assert "zscore(size)" in child.expression

    def test_crossover_weighted_combine(self):
        crosser = CrossoverOperator(CrossoverConfig())
        p1 = FactorGenome(factor_id="a", expression="rank(roa)")
        p2 = FactorGenome(factor_id="b", expression="zscore(size)")
        child = crosser.crossover_by_type(p1, p2, "weighted_combine")
        assert child is not None
        assert "*" in child.expression

    def test_crossover_same_seed_reproducible(self):
        config = CrossoverConfig(crossover_rate=1.0, max_children=2, seed=42)
        crosser1 = CrossoverOperator(config)
        crosser2 = CrossoverOperator(config)
        p1 = FactorGenome(factor_id="a", expression="rank(roa)")
        p2 = FactorGenome(factor_id="b", expression="zscore(size)")
        c1 = crosser1.crossover(p1, p2)
        c2 = crosser2.crossover(p1, p2)
        assert len(c1) == len(c2)
        for a, b in zip(c1, c2):
            assert a.expression == b.expression

    def test_crossover_different_seed_can_differ(self):
        config1 = CrossoverConfig(crossover_rate=1.0, max_children=2, seed=1)
        config2 = CrossoverConfig(crossover_rate=1.0, max_children=2, seed=2)
        crosser1 = CrossoverOperator(config1)
        crosser2 = CrossoverOperator(config2)
        p1 = FactorGenome(factor_id="a", expression="rank(roa)")
        p2 = FactorGenome(factor_id="b", expression="zscore(size)")
        c1 = crosser1.crossover(p1, p2)
        c2 = crosser2.crossover(p1, p2)
        assert len(c1) > 0 or len(c2) > 0

    def test_crossover_zero_rate_returns_empty(self):
        config = CrossoverConfig(crossover_rate=0.0, max_children=2, seed=1)
        crosser = CrossoverOperator(config)
        p1 = FactorGenome(factor_id="a", expression="rank(roa)")
        p2 = FactorGenome(factor_id="b", expression="zscore(size)")
        children = crosser.crossover(p1, p2)
        assert children == []

    def test_crossover_same_parent_expression_deduped(self):
        config = CrossoverConfig(crossover_rate=1.0, max_children=2, seed=1)
        crosser = CrossoverOperator(config)
        p1 = FactorGenome(factor_id="a", expression="rank(roa)")
        p2 = FactorGenome(factor_id="b", expression="rank(roa)")  # Same expression
        children = crosser.crossover(p1, p2)
        # Children identical to parents should be filtered out
        for c in children:
            assert c.expression != "rank(roa)"

    def test_crossover_empty_parent_handled(self):
        config = CrossoverConfig(crossover_rate=1.0, max_children=2, seed=1)
        crosser = CrossoverOperator(config)
        p1 = FactorGenome(factor_id="a", expression="")
        p2 = FactorGenome(factor_id="b", expression="zscore(size)")
        children = crosser.crossover(p1, p2)
        assert children == []

    def test_crossover_does_not_use_test_metrics(self):
        config = CrossoverConfig(crossover_rate=1.0, max_children=1, seed=3)
        crosser = CrossoverOperator(config)
        p1 = FactorGenome(factor_id="a", expression="rank(roa)")
        p1.metadata = {"test_metrics": {"ic": 0.99}}
        p2 = FactorGenome(factor_id="b", expression="zscore(size)")
        children = crosser.crossover(p1, p2)
        assert len(children) > 0
        assert "test_metrics" not in children[0].metadata

    def test_crossover_max_children_zero(self):
        config = CrossoverConfig(crossover_rate=1.0, max_children=0, seed=1)
        crosser = CrossoverOperator(config)
        p1 = FactorGenome(factor_id="a", expression="rank(roa)")
        p2 = FactorGenome(factor_id="b", expression="zscore(size)")
        children = crosser.crossover(p1, p2)
        assert children == []

    def test_crossover_parent_order_independent(self):
        config = CrossoverConfig(crossover_rate=1.0, max_children=2, seed=42)
        crosser1 = CrossoverOperator(config)
        crosser2 = CrossoverOperator(config)
        p1 = FactorGenome(factor_id="a", expression="rank(roa)")
        p2 = FactorGenome(factor_id="b", expression="zscore(size)")
        # Use crossover_by_type for deterministic comparison
        c1 = crosser1.crossover_by_type(p1, p2, "expression_mix")
        c2 = crosser2.crossover_by_type(p2, p1, "expression_mix")
        assert c1 is not None
        assert c2 is not None
        assert c1.expression == c2.expression

    def test_crossover_supported_types(self):
        crosser = CrossoverOperator()
        types = crosser.supported_types()
        assert "expression_mix" in types
        assert "weighted_combine" in types

    def test_crossover_invalid_type_returns_none(self):
        crosser = CrossoverOperator()
        p1 = FactorGenome(factor_id="a", expression="rank(roa)")
        p2 = FactorGenome(factor_id="b", expression="zscore(size)")
        result = crosser.crossover_by_type(p1, p2, "nonexistent")
        assert result is None

    def test_crossover_by_type_stable_seed(self):
        config = CrossoverConfig(seed=42)
        crosser1 = CrossoverOperator(config)
        crosser2 = CrossoverOperator(config)
        p1 = FactorGenome(factor_id="a", expression="rank(roa)")
        p2 = FactorGenome(factor_id="b", expression="zscore(size)")
        c1 = crosser1.crossover_by_type(p1, p2, "weighted_combine")
        c2 = crosser2.crossover_by_type(p1, p2, "weighted_combine")
        assert c1.expression == c2.expression
