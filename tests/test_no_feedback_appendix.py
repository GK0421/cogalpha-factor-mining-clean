"""Tests for NoFeedbackAppendix."""
from __future__ import annotations

import pytest

from cogalpha.reporting.no_feedback_appendix import NoFeedbackAppendix


class TestNoFeedbackAppendix:
    def test_default_appendix(self):
        app = NoFeedbackAppendix()
        md = app.to_markdown()
        assert "No-Feedback Rule" in md
        assert "Forbidden Actions" in md
        assert "Enforcement Mechanisms" in md
        assert app.no_feedback_enabled is True

    def test_disclaimer_present(self):
        app = NoFeedbackAppendix()
        md = app.to_markdown()
        assert "not investment advice" in md.lower()
        assert "research integrity" in md.lower()

    def test_audit_result(self):
        app = NoFeedbackAppendix(audit_result={
            "passed": True,
            "violations": ["v1"],
        })
        md = app.to_markdown()
        assert "Guard Passed" in md
        assert "True" in md
        assert "v1" in md

    def test_audit_result_no_violations(self):
        app = NoFeedbackAppendix(audit_result={
            "passed": True,
            "violations": [],
        })
        md = app.to_markdown()
        assert "None detected" in md

    def test_to_dict(self):
        app = NoFeedbackAppendix()
        d = app.to_dict()
        assert d["no_feedback_enabled"] is True
        assert "forbidden_actions" in d

    def test_forbidden_actions_populated(self):
        app = NoFeedbackAppendix()
        assert len(app.forbidden_actions) > 0
        assert any("rank_score" in a for a in app.forbidden_actions)

    def test_enforcement_mechanisms_populated(self):
        app = NoFeedbackAppendix()
        assert len(app.enforcement_mechanisms) > 0
        assert any("ContaminationGuard" in m for m in app.enforcement_mechanisms)
