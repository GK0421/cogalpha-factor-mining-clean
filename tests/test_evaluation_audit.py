"""Tests for evaluation audit.

Verify that EvaluationAudit records train-only evaluation metadata.
"""

import pytest
from cogalpha.evaluation.evaluation_audit import EvaluationAudit


class TestEvaluationAudit:
    """Test evaluation audit."""

    def test_to_dict(self):
        audit = EvaluationAudit(
            generation_id=2,
            evaluator_name="MockTrainEvaluator",
            candidate_count=10,
            evaluated_count=10,
            valid_count=8,
            invalid_count=2,
            metric_names=["train_ic"],
            ignored_fields=["test_metrics"],
            seed=42,
        )
        d = audit.to_dict()
        assert d["generation_id"] == 2
        assert d["evaluator_name"] == "MockTrainEvaluator"
        assert d["valid_count"] == 8

    def test_to_json(self):
        audit = EvaluationAudit(generation_id=1, evaluator_name="Mock")
        json_str = audit.to_json()
        assert "generation_id" in json_str

    def test_no_test_metrics(self):
        audit = EvaluationAudit(generation_id=1, evaluator_name="Mock")
        assert "test_metrics" not in audit.to_dict()

    def test_timestamp_auto_set(self):
        audit = EvaluationAudit(generation_id=1, evaluator_name="Mock")
        assert audit.timestamp is not None

    def test_empty_defaults(self):
        audit = EvaluationAudit(generation_id=1, evaluator_name="Mock")
        assert audit.warnings == []
        assert audit.errors == []
