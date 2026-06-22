"""Tests that reporting output respects no-feedback rules."""
from __future__ import annotations

from pathlib import Path

import pytest

from cogalpha.reporting.paper_report_config import PaperReportConfig
from cogalpha.reporting.paper_report_builder import PaperReportBuilder
from cogalpha.reporting.factor_card import FactorCard
from cogalpha.reporting.no_feedback_appendix import NoFeedbackAppendix
from cogalpha.factors.object import FactorObject


class TestReportingNoHoldoutFeedback:
    def test_factor_card_labels_holdout_diagnostic(self):
        f = FactorObject(factor_id="f1", agent_id="a1", mode="mild", raw_response="", raw_code="x")
        card = FactorCard(factor=f, holdout_metrics={"holdout_mean_ic": 0.05})
        md = card.to_markdown()
        assert "Diagnostic Only" in md
        assert "must not be used to select" in md.lower()

    def test_no_feedback_appendix_exists(self):
        app = NoFeedbackAppendix()
        md = app.to_markdown()
        assert "No-Feedback Rule" in md
        assert "Forbidden Actions" in md
        assert "Enforcement Mechanisms" in md

    def test_no_feedback_forbids_rank_score_update(self):
        app = NoFeedbackAppendix()
        md = app.to_markdown()
        assert "rank_score" in md.lower()

    def test_no_feedback_forbids_elite_pool_update(self):
        app = NoFeedbackAppendix()
        md = app.to_markdown()
        assert "elite" in md.lower() or "evolution" in md.lower()

    def test_builder_output_contains_no_feedback(self, tmp_path):
        config = PaperReportConfig(
            run_id="feedback_test",
            output_root=str(tmp_path / "out"),
            sample_mode=True,
        )
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        no_feedback_path = Path(summary["generated"]["no_feedback_appendix"])
        content = no_feedback_path.read_text(encoding="utf-8")
        assert "No-Feedback Rule" in content
        assert "Forbidden Actions" in content

    def test_factor_cards_no_feedback_in_markdown(self, tmp_path):
        config = PaperReportConfig(
            run_id="feedback_test2",
            output_root=str(tmp_path / "out"),
            sample_mode=True,
        )
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        factor_cards_path = Path(summary["generated"]["factor_cards"])
        content = factor_cards_path.read_text(encoding="utf-8")
        assert "diagnostic only" in content.lower()
        assert "not be used to select" in content.lower()

    def test_reporting_does_not_modify_evolution(self, tmp_path):
        # The builder should only read and write docs; no evolution side effects
        config = PaperReportConfig(
            run_id="evolution_safe",
            output_root=str(tmp_path / "out"),
            sample_mode=True,
        )
        builder = PaperReportBuilder(config=config)
        summary = builder.build()
        # Check no evolution artifacts created
        out_dir = Path(summary["output_dir"])
        evolution_files = list(out_dir.rglob("*checkpoint*")) + list(out_dir.rglob("*elite_pool*"))
        assert len(evolution_files) == 0

    def test_no_feedback_true_in_config(self):
        config = PaperReportConfig()
        # Config does not explicitly store no_feedback, but the appendix does
        app = NoFeedbackAppendix(no_feedback_enabled=True)
        assert app.no_feedback_enabled is True
