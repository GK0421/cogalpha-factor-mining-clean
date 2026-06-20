"""Tests for ExperimentLineage."""
from __future__ import annotations

import pytest

from cogalpha.reporting.experiment_lineage import ExperimentLineage, LineageEntry


class TestLineageEntry:
    def test_entry_to_markdown(self):
        entry = LineageEntry(
            stage="Data",
            run_id="r1",
            input_artifacts=["a.parquet"],
            output_artifacts=["b.csv"],
            git_commit="abc123",
            decision_use="train_only",
        )
        md = entry.to_markdown()
        assert "Data (r1)" in md
        assert "abc123" in md
        assert "a.parquet" in md
        assert "b.csv" in md
        assert "train_only" in md

    def test_entry_empty_artifacts(self):
        entry = LineageEntry(stage="Test", run_id="r1")
        md = entry.to_markdown()
        assert "N/A" in md

    def test_entry_allowed_downstream(self):
        entry = LineageEntry(
            stage="Test",
            run_id="r1",
            allowed_downstream=["reporting"],
            forbidden_downstream=["evolution"],
        )
        md = entry.to_markdown()
        assert "Allowed Downstream" in md
        assert "Forbidden Downstream" in md


class TestExperimentLineage:
    def test_empty_lineage(self):
        lineage = ExperimentLineage()
        md = lineage.to_markdown()
        assert "Experiment Lineage" in md
        assert "Total stages documented: 0" in md

    def test_add_entry(self):
        lineage = ExperimentLineage()
        lineage.add(LineageEntry(stage="A", run_id="r1"))
        assert len(lineage.entries) == 1

    def test_lineage_to_markdown(self):
        lineage = ExperimentLineage(run_id="run_1", title="My Lineage")
        lineage.add(LineageEntry(stage="Data", run_id="r1"))
        lineage.add(LineageEntry(stage="Evolution", run_id="r2"))
        md = lineage.to_markdown()
        assert "My Lineage" in md
        assert "Total stages documented: 2" in md
        assert "Data (r1)" in md
        assert "Evolution (r2)" in md
        assert "provenance" in md.lower()

    def test_save_creates_file(self, tmp_path):
        lineage = ExperimentLineage(run_id="r1")
        lineage.add(LineageEntry(stage="S", run_id="r1"))
        path = tmp_path / "lineage.md"
        lineage.save(str(path))
        assert path.exists()
        assert "S (r1)" in path.read_text(encoding="utf-8")
