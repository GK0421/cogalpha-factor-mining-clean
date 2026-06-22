"""Tests for PaperReportBuilder."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from cogalpha.reporting.paper_report_builder import PaperReportBuilder
from cogalpha.reporting.paper_report_config import PaperReportConfig


class TestPaperReportBuilder:
    def _make_config(self, tmp_path, **kwargs):
        defaults = dict(
            run_id="test_run",
            output_root=str(tmp_path / "paper_reporting"),
            sample_mode=True,
        )
        defaults.update(kwargs)
        return PaperReportConfig(**defaults)

    def test_build_creates_output_dir(self, tmp_path):
        config = self._make_config(tmp_path)
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        assert Path(summary["output_dir"]).exists()

    def test_build_generates_index(self, tmp_path):
        config = self._make_config(tmp_path)
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        index_path = Path(summary["generated"]["master_index"])
        assert index_path.exists()
        content = index_path.read_text(encoding="utf-8")
        assert "Paper Reproducibility Package" in content
        assert "test_run" in content

    def test_build_generates_config_json(self, tmp_path):
        config = self._make_config(tmp_path)
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        config_path = Path(summary["generated"]["config_json"])
        assert config_path.exists()
        data = json.loads(config_path.read_text(encoding="utf-8"))
        assert data["run_id"] == "test_run"

    def test_build_generates_lineage(self, tmp_path):
        config = self._make_config(tmp_path, include_lineage=True)
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        assert "experiment_lineage" in summary["generated"]
        path = Path(summary["generated"]["experiment_lineage"])
        assert path.exists()
        assert "Experiment Lineage" in path.read_text(encoding="utf-8")

    def test_build_generates_factor_cards(self, tmp_path):
        config = self._make_config(tmp_path, include_factor_cards=True)
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        assert "factor_cards" in summary["generated"]
        path = Path(summary["generated"]["factor_cards"])
        assert path.exists()
        content = path.read_text(encoding="utf-8")
        assert "Factor Cards" in content
        assert "sample_momentum" in content

    def test_build_generates_model_card(self, tmp_path):
        config = self._make_config(tmp_path, include_model_card=True)
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        path = Path(summary["generated"]["model_card"])
        assert path.exists()
        assert "Model Card" in path.read_text(encoding="utf-8")

    def test_build_generates_data_audit(self, tmp_path):
        config = self._make_config(tmp_path, include_data_audit=True)
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        path = Path(summary["generated"]["data_audit_card"])
        assert path.exists()
        assert "Data Quality Audit Card" in path.read_text(encoding="utf-8")

    def test_build_generates_leakage_appendix(self, tmp_path):
        config = self._make_config(tmp_path, include_leakage_appendix=True)
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        path = Path(summary["generated"]["leakage_appendix"])
        assert path.exists()
        assert "Leakage Control" in path.read_text(encoding="utf-8")

    def test_build_generates_no_feedback_appendix(self, tmp_path):
        config = self._make_config(tmp_path, include_no_feedback_appendix=True)
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        path = Path(summary["generated"]["no_feedback_appendix"])
        assert path.exists()
        assert "No-Feedback Rule" in path.read_text(encoding="utf-8")

    def test_build_generates_reproducibility(self, tmp_path):
        config = self._make_config(tmp_path, include_reproducibility=True)
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        path = Path(summary["generated"]["reproducibility_report"])
        assert path.exists()
        assert "Reproducibility Report" in path.read_text(encoding="utf-8")

    def test_build_generates_methodology(self, tmp_path):
        config = self._make_config(tmp_path, include_methodology=True)
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        path = Path(summary["generated"]["methodology_report"])
        assert path.exists()
        assert "Methodology Report" in path.read_text(encoding="utf-8")

    def test_build_generates_limitations(self, tmp_path):
        config = self._make_config(tmp_path, include_limitations=True)
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        path = Path(summary["generated"]["limitation_statement"])
        assert path.exists()
        assert "Limitation Statement" in path.read_text(encoding="utf-8")

    def test_build_respects_flags(self, tmp_path):
        config = self._make_config(
            tmp_path,
            include_lineage=False,
            include_factor_cards=False,
            include_model_card=False,
            include_data_audit=False,
            include_leakage_appendix=False,
            include_no_feedback_appendix=False,
            include_reproducibility=False,
            include_methodology=False,
            include_limitations=False,
        )
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        # Only index and config should be generated
        assert "master_index" in summary["generated"]
        assert "config_json" in summary["generated"]
        assert "experiment_lineage" not in summary["generated"]
        assert "factor_cards" not in summary["generated"]
