"""Tests for mock train evaluator.

Verify that MockTrainEvaluator is deterministic, train-only, and safe.
"""

import pytest
from cogalpha.evaluation.train_evaluator import MockTrainEvaluator
from cogalpha.factors.object import FactorObject


class TestMockTrainEvaluator:
    """Test mock train evaluator."""

    def test_evaluate_one_returns_train_metrics(self):
        ev = MockTrainEvaluator(seed=42)
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="rank(size)")
        result = ev.evaluate_one(f)
        assert result.is_valid()
        for key in result.train_metrics:
            assert key.startswith("train_")

    def test_evaluate_batch(self):
        ev = MockTrainEvaluator(seed=42)
        f1 = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="rank(size)")
        f2 = FactorObject(factor_id="f2", agent_id="a", mode="test", raw_response="r", raw_code="zscore(lev)")
        results = ev.evaluate_batch([f1, f2])
        assert len(results) == 2
        assert all(r.is_valid() for r in results)

    def test_same_expression_same_seed_same_metrics(self):
        ev1 = MockTrainEvaluator(seed=42)
        ev2 = MockTrainEvaluator(seed=42)
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="rank(size)")
        r1 = ev1.evaluate_one(f)
        r2 = ev2.evaluate_one(f)
        assert r1.train_metrics == r2.train_metrics

    def test_different_expression_different_metrics(self):
        ev = MockTrainEvaluator(seed=42)
        f1 = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="rank(size)")
        f2 = FactorObject(factor_id="f2", agent_id="a", mode="test", raw_response="r", raw_code="zscore(lev)")
        r1 = ev.evaluate_one(f1)
        r2 = ev.evaluate_one(f2)
        assert r1.train_metrics != r2.train_metrics

    def test_different_seed_different_metrics(self):
        ev1 = MockTrainEvaluator(seed=1)
        ev2 = MockTrainEvaluator(seed=2)
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="rank(size)")
        r1 = ev1.evaluate_one(f)
        r2 = ev2.evaluate_one(f)
        assert r1.train_metrics != r2.train_metrics

    def test_ignores_test_metrics(self):
        ev = MockTrainEvaluator(seed=42)
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="rank(size)")
        f.test_metrics = {"ic": 0.99}
        result = ev.evaluate_one(f)
        assert "test_metrics" not in result.train_metrics
        assert result.train_metrics["train_ic"] != 0.99

    def test_evaluate_batch_error_handling(self):
        ev = MockTrainEvaluator(seed=42)
        # Pass None to trigger error handling
        results = ev.evaluate_batch([None])
        assert len(results) == 1
        assert results[0].status == "error"

    def test_metric_ranges_realistic(self):
        ev = MockTrainEvaluator(seed=42)
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="rank(size)")
        result = ev.evaluate_one(f)
        m = result.train_metrics
        assert -0.5 <= m["train_ic"] <= 0.5
        assert -0.5 <= m["train_rank_ic"] <= 0.5
        assert 0 <= m["train_ir"] <= 2
        assert 0 <= m["train_turnover"] <= 0.5
        assert 0.5 <= m["train_coverage"] <= 1.0
        assert 0 <= m["train_missing_rate"] <= 0.2

    def test_no_network_access(self):
        ev = MockTrainEvaluator(seed=42)
        assert not ev.contract.allow_network

    def test_no_external_io(self):
        ev = MockTrainEvaluator(seed=42)
        assert not ev.contract.allow_external_io
