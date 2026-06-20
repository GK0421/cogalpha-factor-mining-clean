"""Tests for candidate update utilities.

Verify that apply_evaluation_result only writes train metrics and clears test metrics.
"""

import pytest
from cogalpha.evaluation.candidate_update import apply_evaluation_result, apply_evaluation_results
from cogalpha.evaluation.evaluation_result import EvaluationResult
from cogalpha.factors.object import FactorObject


class TestCandidateUpdate:
    """Test candidate update."""

    def test_apply_writes_train_metrics(self):
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
        result = EvaluationResult(factor_id="f1", train_metrics={"train_ic": 0.1})
        updated = apply_evaluation_result(f, result)
        assert updated.train_metrics == {"train_ic": 0.1}

    def test_apply_clears_test_metrics(self):
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
        f.test_metrics = {"ic": 0.99}
        result = EvaluationResult(factor_id="f1", train_metrics={"train_ic": 0.1})
        updated = apply_evaluation_result(f, result)
        assert updated.test_metrics == {}

    def test_apply_does_not_mutate_original(self):
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
        f.test_metrics = {"ic": 0.99}
        result = EvaluationResult(factor_id="f1", train_metrics={"train_ic": 0.1})
        apply_evaluation_result(f, result)
        assert f.test_metrics == {"ic": 0.99}

    def test_apply_writes_evaluation_status(self):
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
        result = EvaluationResult(factor_id="f1", train_metrics={}, status="error", error="fail")
        updated = apply_evaluation_result(f, result)
        assert updated.evaluation_status == "error"
        assert updated.evaluation_error == "fail"

    def test_apply_batch(self):
        f1 = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
        f2 = FactorObject(factor_id="f2", agent_id="a", mode="test", raw_response="r", raw_code="c")
        r1 = EvaluationResult(factor_id="f1", train_metrics={"train_ic": 0.1})
        r2 = EvaluationResult(factor_id="f2", train_metrics={"train_ic": 0.2})
        updated = apply_evaluation_results([f1, f2], [r1, r2])
        assert len(updated) == 2
        assert updated[0].train_metrics == {"train_ic": 0.1}
        assert updated[1].train_metrics == {"train_ic": 0.2}

    def test_apply_batch_mismatch_raises(self):
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
        r = EvaluationResult(factor_id="f1", train_metrics={})
        with pytest.raises(ValueError):
            apply_evaluation_results([f], [r, r])
