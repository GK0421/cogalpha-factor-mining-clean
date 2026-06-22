"""Tests for contamination guard.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from cogalpha.holdout.contamination_guard import ContaminationGuard, ContaminationGuardResult
from cogalpha.holdout.frozen_factor_library import FrozenFactorLibrary
from cogalpha.holdout.holdout_evaluator import HoldoutEvaluationResult
from cogalpha.factors.object import FactorObject


class TestContaminationGuard:
    def _make_factor(self, factor_id: str = "f1") -> FactorObject:
        return FactorObject(
            factor_id=factor_id,
            agent_id="test",
            mode="train",
            raw_response="",
            raw_code="df['close']",
        )

    def _make_result(self, factor_id: str = "f1", valid: bool = True) -> HoldoutEvaluationResult:
        return HoldoutEvaluationResult(
            factor_id=factor_id,
            holdout_metrics={"holdout_mean_ic": 0.05} if valid else {},
            status="ok" if valid else "error",
        )

    def test_normal_audit_passes(self):
        f1 = self._make_factor()
        lib = FrozenFactorLibrary(factors=[f1])
        guard = ContaminationGuard()
        result = guard.check(
            library_hash_before=lib.library_hash,
            library_hash_after=lib.library_hash,
            holdout_results=[self._make_result()],
            no_feedback=True,
            output_path="outputs/holdout_audit/test",
        )
        assert result.passed is True
        assert result.violations == []

    def test_library_hash_change_fails(self):
        f1 = self._make_factor()
        lib = FrozenFactorLibrary(factors=[f1])
        guard = ContaminationGuard()
        result = guard.check(
            library_hash_before=lib.library_hash,
            library_hash_after="different_hash",
            holdout_results=[self._make_result()],
            no_feedback=True,
        )
        assert result.passed is False
        assert any("hash changed" in v for v in result.violations)

    def test_no_feedback_false_fails(self):
        f1 = self._make_factor()
        lib = FrozenFactorLibrary(factors=[f1])
        guard = ContaminationGuard()
        result = guard.check(
            library_hash_before=lib.library_hash,
            library_hash_after=lib.library_hash,
            holdout_results=[self._make_result()],
            no_feedback=False,
        )
        assert result.passed is False
        assert any("no_feedback" in v for v in result.violations)

    def test_non_holdout_output_path_fails(self):
        f1 = self._make_factor()
        lib = FrozenFactorLibrary(factors=[f1])
        guard = ContaminationGuard()
        result = guard.check(
            library_hash_before=lib.library_hash,
            library_hash_after=lib.library_hash,
            holdout_results=[self._make_result()],
            no_feedback=True,
            output_path="outputs/evolution/test",
        )
        assert result.passed is False
        assert any("Output path" in v for v in result.violations)

    def test_train_metrics_in_results_fails(self):
        guard = ContaminationGuard()
        result = HoldoutEvaluationResult(
            factor_id="f1",
            holdout_metrics={"train_mean_ic": 0.05},
            status="ok",
        )
        check = guard.check(
            library_hash_before="hash1",
            library_hash_after="hash1",
            holdout_results=[result],
            no_feedback=True,
        )
        assert check.passed is False
        assert any("train_" in v for v in check.violations)

    def test_test_metrics_in_results_fails(self):
        guard = ContaminationGuard()
        result = HoldoutEvaluationResult(
            factor_id="f1",
            holdout_metrics={"test_mean_ic": 0.05},
            status="ok",
        )
        check = guard.check(
            library_hash_before="hash1",
            library_hash_after="hash1",
            holdout_results=[result],
            no_feedback=True,
        )
        assert check.passed is False
        assert any("test_" in v for v in check.violations)

    def test_rank_score_in_results_fails(self):
        guard = ContaminationGuard()
        result = HoldoutEvaluationResult(
            factor_id="f1",
            holdout_metrics={"rank_score": 0.5},
            status="ok",
        )
        check = guard.check(
            library_hash_before="hash1",
            library_hash_after="hash1",
            holdout_results=[result],
            no_feedback=True,
        )
        assert check.passed is False
        assert any("rank_score" in v for v in check.violations)

    def test_no_feedback_confirmed(self):
        guard = ContaminationGuard()
        result = guard.check(
            library_hash_before="hash1",
            library_hash_after="hash1",
            holdout_results=[self._make_result()],
            no_feedback=True,
        )
        assert result.no_feedback_confirmed is True

    def test_library_unchanged_check(self):
        f1 = self._make_factor()
        lib = FrozenFactorLibrary(factors=[f1])
        guard = ContaminationGuard()
        assert guard.check_library_unchanged(lib, lib.library_hash) is True
        assert guard.check_library_unchanged(lib, "wrong_hash") is False

    def test_contamination_guard_result_to_dict(self):
        result = ContaminationGuardResult(
            passed=True,
            violations=[],
            checked_paths=["a", "b"],
            library_hash_before="h1",
            library_hash_after="h1",
        )
        d = result.to_dict()
        assert d["passed"] is True
        assert d["checked_paths"] == ["a", "b"]

    def test_multiple_violations(self):
        guard = ContaminationGuard()
        result = HoldoutEvaluationResult(
            factor_id="f1",
            holdout_metrics={"train_mean_ic": 0.05, "test_mean_ic": 0.03, "rank_score": 0.5},
            status="ok",
        )
        check = guard.check(
            library_hash_before="hash1",
            library_hash_after="hash2",
            holdout_results=[result],
            no_feedback=False,
        )
        assert check.passed is False
        assert len(check.violations) >= 4
