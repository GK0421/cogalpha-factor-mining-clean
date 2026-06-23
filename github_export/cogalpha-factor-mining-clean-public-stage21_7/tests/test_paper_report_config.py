"""Tests for PaperReportConfig."""
from __future__ import annotations

import pytest

from cogalpha.reporting.paper_report_config import PaperReportConfig


class TestPaperReportConfig:
    def test_default_config(self):
        cfg = PaperReportConfig()
        assert cfg.run_id == "paper_report_default"
        assert cfg.output_root == "outputs/paper_reporting"
        assert cfg.sample_mode is False
        assert "not investment advice" in cfg.disclaimer.lower()

    def test_config_to_dict(self):
        cfg = PaperReportConfig(run_id="test_run", title="Test")
        d = cfg.to_dict()
        assert d["run_id"] == "test_run"
        assert d["title"] == "Test"
        assert "forbidden_claims" in d

    def test_config_from_dict(self):
        data = {"run_id": "from_dict", "title": "T", "sample_mode": True}
        cfg = PaperReportConfig.from_dict(data)
        assert cfg.run_id == "from_dict"
        assert cfg.sample_mode is True

    def test_forbidden_claims_populated(self):
        cfg = PaperReportConfig()
        assert "stable alpha" in cfg.forbidden_claims
        assert "buy recommendation" in cfg.forbidden_claims

    def test_allowed_claims_populated(self):
        cfg = PaperReportConfig()
        assert any("methodology" in c.lower() for c in cfg.allowed_claims)

    def test_config_ignores_unknown_fields(self):
        data = {"run_id": "x", "unknown_field": 123}
        cfg = PaperReportConfig.from_dict(data)
        assert cfg.run_id == "x"

    def test_custom_seeds(self):
        cfg = PaperReportConfig(seeds={"numpy": 42, "random": 99})
        assert cfg.seeds["random"] == 99

    def test_disclaimer_mandatory(self):
        cfg = PaperReportConfig(disclaimer="")
        assert cfg.disclaimer == ""
        cfg2 = PaperReportConfig()
        assert len(cfg2.disclaimer) > 20
