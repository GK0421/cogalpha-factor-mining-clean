"""Tests for HoldoutContract.
"""
from __future__ import annotations

import pytest

from cogalpha.holdout.holdout_contract import HoldoutContract


class TestHoldoutContract:
    def test_valid_contract(self):
        c = HoldoutContract(
            train_start="2011-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash="abc123",
        )
        assert c.train_start == "2011-01-01"
        assert c.holdout_start == "2020-01-01"
        assert c.no_feedback is True

    def test_train_end_must_be_before_holdout_start(self):
        with pytest.raises(ValueError, match="train_end"):
            HoldoutContract(
                train_start="2011-01-01",
                train_end="2020-01-01",
                holdout_start="2020-01-01",
                holdout_end="2020-12-31",
                factor_library_hash="abc123",
            )

    def test_overlap_rejected(self):
        with pytest.raises(ValueError, match="train_end"):
            HoldoutContract(
                train_start="2011-01-01",
                train_end="2020-06-30",
                holdout_start="2020-01-01",
                holdout_end="2020-12-31",
                factor_library_hash="abc123",
            )

    def test_holdout_start_after_holdout_end_rejected(self):
        with pytest.raises(ValueError, match="holdout_start"):
            HoldoutContract(
                train_start="2011-01-01",
                train_end="2019-12-31",
                holdout_start="2021-01-01",
                holdout_end="2020-12-31",
                factor_library_hash="abc123",
            )

    def test_train_start_after_train_end_rejected(self):
        with pytest.raises(ValueError, match="train_start"):
            HoldoutContract(
                train_start="2020-01-01",
                train_end="2019-12-31",
                holdout_start="2020-06-01",
                holdout_end="2020-12-31",
                factor_library_hash="abc123",
            )

    def test_empty_hash_rejected(self):
        with pytest.raises(ValueError, match="factor_library_hash"):
            HoldoutContract(
                train_start="2011-01-01",
                train_end="2019-12-31",
                holdout_start="2020-01-01",
                holdout_end="2020-12-31",
                factor_library_hash="",
            )

    def test_no_feedback_default(self):
        c = HoldoutContract(
            train_start="2011-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash="abc123",
        )
        assert c.no_feedback is True

    def test_no_feedback_can_be_false(self):
        c = HoldoutContract(
            train_start="2011-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash="abc123",
            no_feedback=False,
        )
        assert c.no_feedback is False

    def test_to_dict(self):
        c = HoldoutContract(
            train_start="2011-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash="abc123",
            audit_run_id="audit_001",
        )
        d = c.to_dict()
        assert d["train_start"] == "2011-01-01"
        assert d["holdout_end"] == "2020-12-31"
        assert d["factor_library_hash"] == "abc123"
        assert d["audit_run_id"] == "audit_001"
        assert d["no_feedback"] is True

    def test_from_dict(self):
        data = {
            "train_start": "2011-01-01",
            "train_end": "2019-12-31",
            "holdout_start": "2020-01-01",
            "holdout_end": "2020-12-31",
            "factor_library_hash": "abc123",
            "audit_run_id": "audit_002",
            "no_feedback": False,
        }
        c = HoldoutContract.from_dict(data)
        assert c.train_start == "2011-01-01"
        assert c.no_feedback is False
        assert c.audit_run_id == "audit_002"

    def test_immutable(self):
        c = HoldoutContract(
            train_start="2011-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash="abc123",
        )
        with pytest.raises(AttributeError):
            c.no_feedback = False

    def test_invalid_date_format(self):
        with pytest.raises(ValueError, match="Invalid date format"):
            HoldoutContract(
                train_start="not-a-date",
                train_end="2019-12-31",
                holdout_start="2020-01-01",
                holdout_end="2020-12-31",
                factor_library_hash="abc123",
            )
