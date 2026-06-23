"""Tests for ReproducibilityReport."""
from __future__ import annotations

import pytest

from cogalpha.reporting.reproducibility_report import ReproducibilityReport


class TestReproducibilityReport:
    def test_default_report(self):
        report = ReproducibilityReport()
        md = report.to_markdown()
        assert "Reproducibility Report" in md
        assert "Seeds" in md
        assert "Package Versions" in md
        assert "Rerun Instructions" in md

    def test_git_commit(self):
        report = ReproducibilityReport(git_commit="abc123")
        md = report.to_markdown()
        assert "abc123" in md

    def test_custom_seeds(self):
        report = ReproducibilityReport(seeds={"numpy": 42, "random": 99})
        md = report.to_markdown()
        assert "42" in md
        assert "99" in md

    def test_artifact_hashes(self):
        report = ReproducibilityReport(artifact_hashes={
            "factor_library": "hash1",
            "holdout_metrics": "hash2",
        })
        md = report.to_markdown()
        assert "hash1" in md
        assert "hash2" in md

    def test_disclaimer_present(self):
        report = ReproducibilityReport()
        md = report.to_markdown()
        assert "not investment advice" in md.lower()
        assert "environmental differences" in md.lower()

    def test_to_dict(self):
        report = ReproducibilityReport(git_commit="g1")
        d = report.to_dict()
        assert d["git_commit"] == "g1"
        assert "seeds" in d

    def test_rerun_instructions_present(self):
        report = ReproducibilityReport()
        md = report.to_markdown()
        assert "Clone the repository" in md
