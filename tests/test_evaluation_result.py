"""Tests for evaluation result.

Verify that EvaluationResult only contains train metrics and proper metadata.
"""

import pytest
from cogalpha.evaluation.evaluation_result import EvaluationResult


class TestEvaluationResult:
    """Test evaluation result."""

    def test_is_valid_ok(self):
        r = EvaluationResult(factor_id="f1", train_metrics={"train_ic": 0.1})
        assert r.is_valid()

    def test_is_valid_error(self):
        r = EvaluationResult(factor_id="f1", train_metrics={}, status="error", error="failed")
        assert not r.is_valid()

    def test_primary_score(self):
        r = EvaluationResult(factor_id="f1", train_metrics={"train_ic": 0.15})
        assert r.primary_score("train_ic") == 0.15

    def test_primary_score_missing(self):
        r = EvaluationResult(factor_id="f1", train_metrics={})
        assert r.primary_score("train_ic") is None

    def test_to_candidate_update(self):
        r = EvaluationResult(factor_id="f1", train_metrics={"train_ic": 0.1}, status="ok")
        update = r.to_candidate_update()
        assert "train_metrics" in update
        assert "evaluation_status" in update
        assert "evaluation_error" in update
        assert "test_metrics" not in update

    def test_evaluated_at_auto_set(self):
        r = EvaluationResult(factor_id="f1")
        assert r.evaluated_at is not None

    def test_no_test_metrics_in_result(self):
        r = EvaluationResult(factor_id="f1", train_metrics={"train_ic": 0.1})
        assert "test_metrics" not in r.train_metrics
