"""Tests for audit export.

Verify CSV and JSONL export of evolution results.
"""

import csv
import json
import tempfile
from pathlib import Path

import pytest
from cogalpha.evolution.audit_export import AuditExporter
from cogalpha.evolution.generation_report import GenerationRunResult
from cogalpha.evolution.evolution_result import EvolutionResult
from cogalpha.evolution.generation_state import GenerationState
from cogalpha.factors.object import FactorObject


class TestAuditExporter:
    """Test audit export."""

    def test_export_audit_trail(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = AuditExporter(tmpdir)
            result = GenerationRunResult(
                audit_trail=[{"gen": 0}, {"gen": 1}],
            )
            path = exporter.export_audit_trail(result, "run_1")
            assert path.exists()
            with open(path) as f:
                lines = f.readlines()
            assert len(lines) == 2

    def test_export_generation_summary(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = AuditExporter(tmpdir)
            f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
            f.train_metrics = {"train_ic": 0.1}
            gen_result = EvolutionResult(
                generation_state=GenerationState(generation_id=0, candidate_count=3, elite_count=1, selected_parent_count=2),
                ranked_candidates=[f],
            )
            run_result = GenerationRunResult(generations=[gen_result])
            path = exporter.export_generation_summary(run_result, "run_1")
            assert path.exists()

    def test_export_best_factors(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = AuditExporter(tmpdir)
            f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
            f.train_metrics = {"train_ic": 0.15, "train_rank_ic": 0.2}
            run_result = GenerationRunResult(final_elite=[f])
            path = exporter.export_best_factors(run_result, "run_1")
            assert path.exists()
            with open(path) as f:
                reader = csv.reader(f)
                rows = list(reader)
            assert len(rows) == 2  # header + 1 row
            assert rows[1][0] == "f1"

    def test_export_all(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = AuditExporter(tmpdir)
            run_result = GenerationRunResult()
            paths = exporter.export_all(run_result, "run_1")
            assert "audit_trail" in paths
            assert "generation_summary" in paths
            assert "best_factors" in paths
            assert all(p.exists() for p in paths.values())

    def test_best_factors_no_test_metrics(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = AuditExporter(tmpdir)
            f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
            f.train_metrics = {"train_ic": 0.1, "test_ic": 0.99}
            run_result = GenerationRunResult(final_elite=[f])
            path = exporter.export_best_factors(run_result, "run_1")
            with open(path) as f:
                reader = csv.reader(f)
                rows = list(reader)
            assert "test_ic" not in rows[0]
