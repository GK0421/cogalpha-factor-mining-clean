"""Tests for LeakageAppendix."""
from __future__ import annotations

import pytest

from cogalpha.reporting.leakage_appendix import LeakageAppendix


class TestLeakageAppendix:
    def test_default_appendix(self):
        app = LeakageAppendix()
        md = app.to_markdown()
        assert "Leakage Control" in md
        assert "Detection Rules" in md
        assert "Prevention Measures" in md

    def test_disclaimer_present(self):
        app = LeakageAppendix()
        md = app.to_markdown()
        assert "not guarantee absence" in md.lower()
        assert "not investment advice" in md.lower()

    def test_audit_results(self):
        app = LeakageAppendix(audit_results=[
            {"factor_id": "f1", "status": "passed"},
            {"factor_id": "f2", "status": "suspected"},
        ])
        md = app.to_markdown()
        assert "f1" in md
        assert "passed" in md
        assert "f2" in md
        assert "suspected" in md

    def test_to_dict(self):
        app = LeakageAppendix()
        d = app.to_dict()
        assert "detection_rules" in d
        assert "prevention_measures" in d

    def test_notes(self):
        app = LeakageAppendix(notes="Extra note")
        md = app.to_markdown()
        assert "Extra note" in md

    def test_detection_rules_populated(self):
        app = LeakageAppendix()
        assert len(app.detection_rules) > 0
        assert any("future" in r.lower() for r in app.detection_rules)
