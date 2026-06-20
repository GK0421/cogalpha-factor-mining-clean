"""Tests for holdout report without secrets.
"""
from __future__ import annotations

import pytest

from cogalpha.reports.holdout_report import HoldoutReport
from cogalpha.holdout.holdout_contract import HoldoutContract
from cogalpha.holdout.contamination_guard import ContaminationGuardResult
from cogalpha.holdout.holdout_evaluator import HoldoutEvaluationResult, HoldoutEvaluatorConfig


class TestHoldoutReportNoSecret:
    def _make_contract(self):
        return HoldoutContract(
            train_start="2011-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash="abc123",
        )

    def test_report_generates(self):
        contract = self._make_contract()
        guard = ContaminationGuardResult(passed=True, no_feedback_confirmed=True, library_hash_before="abc123", library_hash_after="abc123")
        results = [
            HoldoutEvaluationResult(
                factor_id="f1",
                holdout_metrics={"holdout_mean_ic": 0.05, "holdout_icir": 0.5, "holdout_long_short_mean": 0.01, "holdout_coverage": 1.0, "holdout_mean_turnover": 0.3},
            ),
        ]
        report = HoldoutReport(
            audit_run_id="audit_001",
            contract=contract,
            library_manifest={"library_hash": "abc123", "factor_count": 1},
            results=results,
            guard_result=guard,
            config=HoldoutEvaluatorConfig(),
        )
        md = report.to_markdown()
        assert "Holdout Audit Report" in md
        assert md != ""

    def test_report_contains_disclaimer(self):
        contract = self._make_contract()
        guard = ContaminationGuardResult(passed=True, no_feedback_confirmed=True, library_hash_before="abc123", library_hash_after="abc123")
        report = HoldoutReport(
            audit_run_id="audit_001",
            contract=contract,
            library_manifest={"library_hash": "abc123", "factor_count": 1},
            results=[],
            guard_result=guard,
            config=HoldoutEvaluatorConfig(),
        )
        md = report.to_markdown()
        assert "Holdout audit is diagnostic only" in md
        assert "No feedback from holdout audit is allowed" in md

    def test_report_no_api_key(self):
        contract = self._make_contract()
        guard = ContaminationGuardResult(passed=True, no_feedback_confirmed=True, library_hash_before="abc123", library_hash_after="abc123")
        report = HoldoutReport(
            audit_run_id="audit_001",
            contract=contract,
            library_manifest={"library_hash": "abc123", "factor_count": 1},
            results=[],
            guard_result=guard,
            config=HoldoutEvaluatorConfig(),
        )
        md = report.to_markdown()
        assert "sk-" not in md or "sk-REDACTED" not in md
        assert "DEEPSEEK" not in md.upper()
        assert "api_key" not in md.lower()

    def test_report_no_investment_advice(self):
        contract = self._make_contract()
        guard = ContaminationGuardResult(passed=True, no_feedback_confirmed=True, library_hash_before="abc123", library_hash_after="abc123")
        report = HoldoutReport(
            audit_run_id="audit_001",
            contract=contract,
            library_manifest={"library_hash": "abc123", "factor_count": 1},
            results=[],
            guard_result=guard,
            config=HoldoutEvaluatorConfig(),
        )
        md = report.to_markdown()
        assert "not investment advice" in md.lower()
        assert "This report is not investment advice" in md

    def test_report_contains_contamination_guard(self):
        contract = self._make_contract()
        guard = ContaminationGuardResult(passed=True, no_feedback_confirmed=True, library_hash_before="abc123", library_hash_after="abc123")
        report = HoldoutReport(
            audit_run_id="audit_001",
            contract=contract,
            library_manifest={"library_hash": "abc123", "factor_count": 1},
            results=[],
            guard_result=guard,
            config=HoldoutEvaluatorConfig(),
        )
        md = report.to_markdown()
        assert "Contamination Guard Result" in md
        assert "Passed" in md

    def test_report_contains_factor_library_hash(self):
        contract = self._make_contract()
        guard = ContaminationGuardResult(passed=True, no_feedback_confirmed=True, library_hash_before="abc123", library_hash_after="abc123")
        report = HoldoutReport(
            audit_run_id="audit_001",
            contract=contract,
            library_manifest={"library_hash": "abc123", "factor_count": 1},
            results=[],
            guard_result=guard,
            config=HoldoutEvaluatorConfig(),
        )
        md = report.to_markdown()
        assert "abc123" in md

    def test_report_diagnostic_only(self):
        contract = self._make_contract()
        guard = ContaminationGuardResult(passed=True, no_feedback_confirmed=True, library_hash_before="abc123", library_hash_after="abc123")
        report = HoldoutReport(
            audit_run_id="audit_001",
            contract=contract,
            library_manifest={"library_hash": "abc123", "factor_count": 1},
            results=[],
            guard_result=guard,
            config=HoldoutEvaluatorConfig(),
        )
        md = report.to_markdown()
        assert "diagnostic only" in md.lower()

    def test_save_creates_file(self, tmp_path):
        contract = self._make_contract()
        guard = ContaminationGuardResult(passed=True, no_feedback_confirmed=True, library_hash_before="abc123", library_hash_after="abc123")
        report = HoldoutReport(
            audit_run_id="audit_001",
            contract=contract,
            library_manifest={"library_hash": "abc123", "factor_count": 1},
            results=[],
            guard_result=guard,
            config=HoldoutEvaluatorConfig(),
        )
        path = tmp_path / "report.md"
        report.save(path)
        assert path.exists()
        content = path.read_text(encoding="utf-8")
        assert "Holdout Audit Report" in content
