"""Tests for MethodologyReport."""
from __future__ import annotations

import pytest

from cogalpha.reporting.methodology_report import MethodologyReport


class TestMethodologyReport:
    def test_default_report(self):
        report = MethodologyReport()
        md = report.to_markdown()
        assert "Methodology Report" in md
        assert "Data Pipeline" in md
        assert "Factor Generation" in md
        assert "Quality Control" in md
        assert "Evaluation Protocol" in md
        assert "Holdout Protocol" in md
        assert "Reporting Protocol" in md

    def test_disclaimer_present(self):
        report = MethodologyReport()
        md = report.to_markdown()
        assert "not investment advice" in md.lower()
        assert "does not validate" in md.lower()

    def test_custom_sections(self):
        report = MethodologyReport(
            data_pipeline=["Step A"],
            factor_generation=["Step B"],
        )
        md = report.to_markdown()
        assert "Step A" in md
        assert "Step B" in md

    def test_limitations(self):
        report = MethodologyReport()
        md = report.to_markdown()
        assert "Limitations" in md
        assert "synthetic data" in md.lower()

    def test_to_dict(self):
        report = MethodologyReport(title="T")
        d = report.to_dict()
        assert d["title"] == "T"
        assert "data_pipeline" in d

    def test_notes(self):
        report = MethodologyReport(notes="Note here")
        md = report.to_markdown()
        assert "Note here" in md
