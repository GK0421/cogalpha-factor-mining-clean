"""Tests for evaluation contract.

Verify that EvaluationContract rejects test metrics and enforces train-only rules.
"""

import pytest
from cogalpha.evaluation.evaluation_contract import EvaluationContract
from cogalpha.factors.object import FactorObject


class TestEvaluationContract:
    """Test evaluation contract enforcement."""

    def test_validate_candidate_input_none(self):
        contract = EvaluationContract()
        with pytest.raises(ValueError):
            contract.validate_candidate_input(None)

    def test_validate_candidate_input_valid(self):
        contract = EvaluationContract()
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
        contract.validate_candidate_input(f)  # Should not raise

    def test_validate_metrics_output_rejects_test_metrics(self):
        contract = EvaluationContract()
        with pytest.raises(ValueError):
            contract.validate_metrics_output({"test_metrics": {}})

    def test_validate_metrics_output_rejects_test_score(self):
        contract = EvaluationContract()
        with pytest.raises(ValueError):
            contract.validate_metrics_output({"test_score": 0.5})

    def test_validate_metrics_output_rejects_holdout_metrics(self):
        contract = EvaluationContract()
        with pytest.raises(ValueError):
            contract.validate_metrics_output({"holdout_metrics": {}})

    def test_validate_metrics_output_rejects_holdout_score(self):
        contract = EvaluationContract()
        with pytest.raises(ValueError):
            contract.validate_metrics_output({"holdout_score": 0.5})

    def test_validate_metrics_output_accepts_train_metrics(self):
        contract = EvaluationContract()
        contract.validate_metrics_output({"train_ic": 0.1, "train_rank_ic": 0.2})

    def test_sanitize_candidate_clears_test_metrics(self):
        contract = EvaluationContract()
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
        f.test_metrics = {"ic": 0.99}
        sanitized = contract.sanitize_candidate(f)
        assert sanitized.test_metrics == {}

    def test_sanitize_does_not_mutate_original(self):
        contract = EvaluationContract()
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
        f.test_metrics = {"ic": 0.99}
        contract.sanitize_candidate(f)
        assert f.test_metrics == {"ic": 0.99}

    def test_ignored_fields_detects_test_metrics(self):
        contract = EvaluationContract()
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
        f.test_metrics = {"ic": 0.99}
        assert "test_metrics" in contract.ignored_fields(f)

    def test_ignored_fields_empty_when_clean(self):
        contract = EvaluationContract()
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
        assert contract.ignored_fields(f) == []
