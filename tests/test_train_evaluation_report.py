"""Tests for train evaluation report."""
from __future__ import annotations

from pathlib import Path

import pytest

from cogalpha.reports.train_evaluation_report import TrainEvaluationReport


class TestTrainEvaluationReport:
    def test_to_markdown_contains_disclaimer(self):
        report = TrainEvaluationReport(
            run_id="test_001",
            data_source="synthetic",
            train_start="2020-01-01",
            train_end="2020-12-31",
            factor_count=10,
            valid_factor_count=8,
            invalid_factor_count=2,
        )
        md = report.to_markdown()
        assert "Train metrics are in-sample diagnostics only" in md
        assert "No holdout or OOS result" in md

    def test_to_markdown_contains_factor_summary(self):
        report = TrainEvaluationReport(
            run_id="test_001",
            factor_count=10,
            valid_factor_count=8,
            invalid_factor_count=2,
        )
        md = report.to_markdown()
        assert "Total factors: 10" in md
        assert "Valid factors: 8" in md
        assert "Invalid factors: 2" in md

    def test_to_markdown_contains_top_factors(self):
        report = TrainEvaluationReport(
            run_id="test_001",
            top_factors=[
                {"factor_id": "f1", "train_mean_ic": 0.05, "train_icir": 0.5},
                {"factor_id": "f2", "train_mean_ic": 0.03, "train_icir": 0.3},
            ],
        )
        md = report.to_markdown()
        assert "f1" in md
        assert "f2" in md

    def test_to_markdown_contains_errors(self):
        report = TrainEvaluationReport(
            run_id="test_001",
            factor_errors=[
                {"factor_id": "bad1", "error": "syntax error"},
            ],
        )
        md = report.to_markdown()
        assert "bad1" in md
        assert "syntax error" in md

    def test_to_markdown_contains_limitations(self):
        report = TrainEvaluationReport(
            run_id="test_001",
            limitations=["Synthetic data", "Train only"],
        )
        md = report.to_markdown()
        assert "Synthetic data" in md
        assert "Train only" in md

    def test_save_creates_file(self, tmp_path):
        report = TrainEvaluationReport(run_id="test_001")
        path = tmp_path / "report.md"
        report.save(path)
        assert path.exists()
        content = path.read_text(encoding="utf-8")
        assert "Train Evaluation Report" in content

    def test_save_creates_parent_dirs(self, tmp_path):
        report = TrainEvaluationReport(run_id="test_001")
        path = tmp_path / "sub" / "dir" / "report.md"
        report.save(path)
        assert path.exists()

    def test_default_values(self):
        report = TrainEvaluationReport(run_id="test_001")
        assert report.git_commit == ""
        assert report.forward_horizon == 5
        assert report.min_cross_section_size == 30
        assert report.top_factors == []
        assert report.factor_errors == []
