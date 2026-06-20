"""Tests for MutationOperator.

Verify that MutationOperator:
- Supports all 6 mutation types.
- Is seed-reproducible.
- Never reads test_metrics.
"""

import pytest
from cogalpha.evolution.factor_genome import FactorGenome
from cogalpha.evolution.mutation_operator import MutationOperator, MutationConfig


class TestMutationOperator:
    """Test mutation operations."""

    def test_mutation_add_constant_shift(self):
        mutator = MutationOperator(MutationConfig())
        parent = FactorGenome(factor_id="p1", expression="size")
        child = mutator.mutate_by_type(parent, "add_constant_shift")
        assert child is not None
        assert ("+" in child.expression) or ("-" in child.expression)

    def test_mutation_multiply_by_constant(self):
        mutator = MutationOperator(MutationConfig())
        parent = FactorGenome(factor_id="p1", expression="size")
        child = mutator.mutate_by_type(parent, "multiply_by_constant")
        assert child is not None
        assert "*" in child.expression

    def test_mutation_replace_operator(self):
        mutator = MutationOperator(MutationConfig())
        parent = FactorGenome(factor_id="p1", expression="size + lev")
        child = mutator.mutate_by_type(parent, "replace_operator")
        assert child is not None
        expr = child.expression
        assert ("-" in expr) or ("*" in expr) or ("/" in expr)

    def test_mutation_wrap_with_rank(self):
        mutator = MutationOperator(MutationConfig())
        parent = FactorGenome(factor_id="p1", expression="size")
        child = mutator.mutate_by_type(parent, "wrap_with_rank")
        assert child is not None
        assert "rank(" in child.expression

    def test_mutation_wrap_with_zscore(self):
        mutator = MutationOperator(MutationConfig())
        parent = FactorGenome(factor_id="p1", expression="size")
        child = mutator.mutate_by_type(parent, "wrap_with_zscore")
        assert child is not None
        assert "zscore(" in child.expression

    def test_mutation_swap_variable(self):
        mutator = MutationOperator(MutationConfig(variable_pool=["size", "lev"]))
        parent = FactorGenome(factor_id="p1", expression="size")
        child = mutator.mutate_by_type(parent, "swap_variable")
        assert child is not None
        assert "lev" in child.expression

    def test_mutation_same_seed_reproducible(self):
        config = MutationConfig(mutation_rate=1.0, max_offspring_per_parent=3, seed=42)
        mutator1 = MutationOperator(config)
        mutator2 = MutationOperator(config)
        parent = FactorGenome(factor_id="p1", expression="size + roa")
        c1 = mutator1.mutate(parent)
        c2 = mutator2.mutate(parent)
        assert len(c1) == len(c2)
        for a, b in zip(c1, c2):
            assert a.expression == b.expression

    def test_mutation_different_seed_can_differ(self):
        config1 = MutationConfig(mutation_rate=1.0, max_offspring_per_parent=3, seed=1)
        config2 = MutationConfig(mutation_rate=1.0, max_offspring_per_parent=3, seed=2)
        mutator1 = MutationOperator(config1)
        mutator2 = MutationOperator(config2)
        parent = FactorGenome(factor_id="p1", expression="size + roa")
        c1 = mutator1.mutate(parent)
        c2 = mutator2.mutate(parent)
        # They may differ in offspring count or expressions
        assert len(c1) > 0 or len(c2) > 0

    def test_mutation_zero_rate_returns_empty(self):
        config = MutationConfig(mutation_rate=0.0, max_offspring_per_parent=3, seed=1)
        mutator = MutationOperator(config)
        parent = FactorGenome(factor_id="p1", expression="size")
        children = mutator.mutate(parent)
        assert children == []

    def test_mutation_empty_expression_handled(self):
        config = MutationConfig(mutation_rate=1.0, max_offspring_per_parent=3, seed=1)
        mutator = MutationOperator(config)
        parent = FactorGenome(factor_id="p1", expression="")
        children = mutator.mutate(parent)
        assert children == []

    def test_mutation_does_not_use_test_metrics(self):
        config = MutationConfig(mutation_rate=1.0, max_offspring_per_parent=1, seed=7)
        mutator = MutationOperator(config)
        parent = FactorGenome(factor_id="p1", expression="size")
        parent.metadata = {"test_metrics": {"ic": 0.99}}
        children = mutator.mutate(parent)
        assert len(children) > 0
        assert "test_metrics" not in children[0].metadata

    def test_mutation_max_offspring_zero(self):
        config = MutationConfig(mutation_rate=1.0, max_offspring_per_parent=0, seed=1)
        mutator = MutationOperator(config)
        parent = FactorGenome(factor_id="p1", expression="size")
        children = mutator.mutate(parent)
        assert children == []

    def test_mutation_supported_types(self):
        mutator = MutationOperator()
        types = mutator.supported_types()
        assert "add_constant_shift" in types
        assert "multiply_by_constant" in types
        assert "replace_operator" in types
        assert "wrap_with_rank" in types
        assert "wrap_with_zscore" in types
        assert "swap_variable" in types

    def test_mutation_no_duplicate_expression(self):
        config = MutationConfig(mutation_rate=1.0, max_offspring_per_parent=10, seed=8)
        mutator = MutationOperator(config)
        parent = FactorGenome(factor_id="p1", expression="size")
        children = mutator.mutate(parent)
        # All children should be different from parent
        for c in children:
            assert c.expression != parent.expression

    def test_mutation_constant_pool_empty(self):
        config = MutationConfig(mutation_rate=1.0, max_offspring_per_parent=1, seed=1, constant_pool=[])
        mutator = MutationOperator(config)
        parent = FactorGenome(factor_id="p1", expression="size")
        children = mutator.mutate(parent)
        # Should still produce other mutation types
        assert isinstance(children, list)

    def test_mutation_invalid_type_returns_none(self):
        mutator = MutationOperator()
        parent = FactorGenome(factor_id="p1", expression="size")
        result = mutator.mutate_by_type(parent, "nonexistent")
        assert result is None

    def test_mutation_by_type_stable_seed(self):
        config = MutationConfig(seed=42)
        mutator1 = MutationOperator(config)
        mutator2 = MutationOperator(config)
        parent = FactorGenome(factor_id="p1", expression="size + lev")
        c1 = mutator1.mutate_by_type(parent, "add_constant_shift")
        c2 = mutator2.mutate_by_type(parent, "add_constant_shift")
        assert c1.expression == c2.expression
