"""Tests that reporting output contains no investment claims."""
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


FORBIDDEN_PHRASES = [
    "stable alpha",
    "buy recommendation",
    "sell recommendation",
    "investment advice",
    "guaranteed return",
    "risk-free",
    "outperformance guarantee",
]


class TestReportingNoInvestmentClaims:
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
            ExperimentLineage(entries=[LineageEntry(stage="S", run_id="r1")]),
        ]

    def test_no_forbidden_phrases_in_modules(self):
        for module in self._all_modules():
            md = module.to_markdown().lower()
            for phrase in FORBIDDEN_PHRASES:
                # "investment advice" is okay if it appears inside a negation like "not investment advice"
                if phrase == "investment advice":
                    continue
                assert phrase not in md, f"{type(module).__name__} contains forbidden phrase: {phrase}"

    def test_limitation_statement_lists_forbidden(self):
        stmt = LimitationStatement()
        md = stmt.to_markdown().lower()
        for phrase in FORBIDDEN_PHRASES:
            if phrase == "investment advice":
                continue
            # LimitationStatement should list them as forbidden, not as claims
            assert phrase in md, f"LimitationStatement should mention {phrase} as forbidden"

    def test_builder_output_no_forbidden(self, tmp_path):
        config = PaperReportConfig(
            run_id="claim_test",
            output_root=str(tmp_path / "out"),
            sample_mode=True,
        )
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        for key, path in summary["generated"].items():
            if key in ("limitation_statement", "master_index", "config_json"):
                continue
            content = Path(path).read_text(encoding="utf-8").lower()
            for phrase in FORBIDDEN_PHRASES:
                if phrase == "investment advice":
                    continue
                assert phrase not in content, f"{key} contains forbidden phrase: {phrase}"

    def test_config_forbidden_claims_listed(self):
        config = PaperReportConfig()
        for phrase in FORBIDDEN_PHRASES:
            assert phrase in [c.lower() for c in config.forbidden_claims]

    def test_disclaimer_present_in_all_modules(self):
        for module in self._all_modules():
            md = module.to_markdown().lower()
            assert "investment advice" in md, f"{type(module).__name__} missing disclaimer"

    def test_limitation_statement_forbids_stable_alpha(self):
        stmt = LimitationStatement()
        md = stmt.to_markdown().lower()
        assert "stable alpha" in md  # It should be listed as forbidden
        assert "does not claim to produce" in md  # It should negate the claim

    def test_no_buy_sell_in_builder(self, tmp_path):
        config = PaperReportConfig(
            run_id="nosell_test",
            output_root=str(tmp_path / "out"),
            sample_mode=True,
        )
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        for key, path in summary["generated"].items():
            if key in ("limitation_statement", "master_index", "config_json"):
                continue
            content = Path(path).read_text(encoding="utf-8").lower()
            assert "buy recommendation" not in content
            assert "sell recommendation" not in content
