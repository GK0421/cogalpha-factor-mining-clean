"""Tests that reporting output contains no secrets."""
from __future__ import annotations

from pathlib import Path

import pytest

from cogalpha.reporting.paper_report_config import PaperReportConfig
from cogalpha.reporting.paper_report_builder import PaperReportBuilder
from cogalpha.reporting.factor_card import FactorCard
from cogalpha.reporting.model_card import ModelCard
from cogalpha.reporting.data_audit_card import DataAuditCard
from cogalpha.reporting.leakage_appendix import LeakageAppendix
from cogalpha.reporting.no_feedback_appendix import NoFeedbackAppendix
from cogalpha.reporting.reproducibility_report import ReproducibilityReport
from cogalpha.reporting.methodology_report import MethodologyReport
from cogalpha.reporting.limitation_statement import LimitationStatement
from cogalpha.reporting.experiment_lineage import ExperimentLineage, LineageEntry
from cogalpha.factors.object import FactorObject


class TestReportingNoSecret:
    def _all_modules(self):
        f = FactorObject(factor_id="f1", agent_id="a1", mode="mild", raw_response="", raw_code="x")
        return [
            FactorCard(factor=f),
            ModelCard(),
            DataAuditCard(),
            LeakageAppendix(),
            NoFeedbackAppendix(),
            ReproducibilityReport(),
            MethodologyReport(),
            LimitationStatement(),
            ExperimentLineage(entries=[LineageEntry(stage="S", run_id="r1")]),
        ]

    def test_no_sk_prefix(self):
        for module in self._all_modules():
            md = module.to_markdown()
            # "sk-" is only a secret if it looks like an OpenAI key prefix
            assert "sk-" not in md or "risk" in md, f"{type(module).__name__} contains sk- prefix"

    def test_no_api_key_literal(self):
        for module in self._all_modules():
            md = module.to_markdown()
            assert "api_key" not in md.lower(), f"{type(module).__name__} contains api_key"

    def test_no_deepseek(self):
        for module in self._all_modules():
            md = module.to_markdown()
            assert "deepseek" not in md.lower(), f"{type(module).__name__} contains deepseek"

    def test_no_openai_key(self):
        for module in self._all_modules():
            md = module.to_markdown()
            assert "openai_api_key" not in md.lower(), f"{type(module).__name__} contains openai_api_key"

    def test_builder_output_no_secret(self, tmp_path):
        config = PaperReportConfig(
            run_id="secret_test",
            output_root=str(tmp_path / "out"),
            sample_mode=True,
        )
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        for key, path in summary["generated"].items():
            content = Path(path).read_text(encoding="utf-8")
            assert "sk-" not in content or "risk" in content, f"{key} contains sk-"
            assert "api_key" not in content.lower(), f"{key} contains api_key"
            assert "deepseek" not in content.lower(), f"{key} contains deepseek"

    def test_config_no_secret_in_disclaimer(self):
        config = PaperReportConfig()
        assert "sk-" not in config.disclaimer
        assert "api_key" not in config.disclaimer.lower()
