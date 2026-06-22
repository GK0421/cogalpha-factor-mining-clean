"""Tests for FactorGenome.

Verify that FactorGenome:
- Never reads test_metrics.
- Produces stable fingerprints.
- Normalizes expressions consistently.
"""

import pytest
from cogalpha.factors.object import FactorObject
from cogalpha.evolution.factor_genome import FactorGenome


def _make_factor(factor_id, raw_code="def f(): pass", test_ic=0.99):
    f = FactorObject(
        factor_id=factor_id,
        agent_id="a1",
        mode="test",
        raw_response="r",
        raw_code=raw_code,
    )
    f.train_metrics = {"ic": 0.1}
    f.test_metrics = {"ic": test_ic}
    return f


class TestFactorGenome:
    """Test FactorGenome operations."""

    def test_factor_genome_from_candidate(self):
        f = _make_factor("f1", raw_code="rank(size)")
        g = FactorGenome.from_factor(f)
        assert g.factor_id == "f1"
        assert g.expression == "rank(size)"
        assert "parent_ids" in g.metadata
        assert "test_metrics" not in g.metadata

    def test_factor_genome_normalized_expression(self):
        g = FactorGenome(factor_id="f1", expression="  RANK(  size  )  ")
        norm = g.normalized_expression()
        assert norm == "rank(size)"

    def test_factor_genome_fingerprint_stable(self):
        g1 = FactorGenome(factor_id="f1", expression="rank(size)")
        g2 = FactorGenome(factor_id="f1", expression="rank(size)")
        assert g1.fingerprint() == g2.fingerprint()

    def test_factor_genome_fingerprint_ignores_whitespace(self):
        g1 = FactorGenome(factor_id="f1", expression="rank(size)")
        g2 = FactorGenome(factor_id="f1", expression="  rank(  size  )  ")
        assert g1.fingerprint() == g2.fingerprint()

    def test_factor_genome_does_not_use_test_metrics(self):
        f = _make_factor("f1", raw_code="rank(size)", test_ic=0.99)
        g = FactorGenome.from_factor(f)
        assert "test_metrics" not in g.metadata
        assert g.expression == "rank(size)"

    def test_factor_genome_to_candidate(self):
        g = FactorGenome(factor_id="f1", expression="rank(size)")
        d = g.to_candidate()
        assert d["factor_id"] == "f1"
        assert d["expression"] == "rank(size)"

    def test_factor_genome_hash_eq(self):
        g1 = FactorGenome(factor_id="f1", expression="rank(size)")
        g2 = FactorGenome(factor_id="f2", expression="rank(size)")
        assert g1 == g2  # Same expression -> same fingerprint
        assert hash(g1) == hash(g2)

    def test_factor_genome_different_expr_not_eq(self):
        g1 = FactorGenome(factor_id="f1", expression="rank(size)")
        g2 = FactorGenome(factor_id="f1", expression="zscore(size)")
        assert g1 != g2
