"""Tests for checkpoint manager.

Verify saving, loading, and redaction of checkpoints.
"""

import json
import tempfile
from pathlib import Path

import pytest
from cogalpha.evolution.checkpoint import CheckpointManager, ResumeState
from cogalpha.evolution.generation_report import GenerationRunResult
from cogalpha.evolution.evolution_result import EvolutionResult
from cogalpha.evolution.generation_state import GenerationState
from cogalpha.factors.object import FactorObject


class TestCheckpointManager:
    """Test checkpoint manager."""

    def test_save_and_load_generation(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            mgr = CheckpointManager(tmpdir)
            result = EvolutionResult(
                generation_state=GenerationState(generation_id=0, candidate_count=3),
            )
            path = mgr.save_generation("run_1", 0, result)
            assert path.exists()
            loaded = mgr.load_generation(path)
            assert loaded["generation_id"] == 0

    def test_save_run_summary(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            mgr = CheckpointManager(tmpdir)
            run_result = GenerationRunResult(
                generations=[],
                final_elite=[],
            )
            path = mgr.save_run_summary(run_result, "run_1")
            assert path.exists()
            loaded = mgr.load_run_summary(path)
            assert loaded["generation_count"] == 0

    def test_redacts_api_key(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            mgr = CheckpointManager(tmpdir)
            run_result = GenerationRunResult(
                generations=[],
                final_elite=[],
                run_diagnostics={"my_api_key": "secret123"},
            )
            path = mgr.save_run_summary(run_result, "run_1")
            with open(path) as f:
                data = json.load(f)
            assert data["run_diagnostics"]["my_api_key"] == "***REDACTED***"

    def test_save_resume_state(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            mgr = CheckpointManager(tmpdir)
            f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
            state = ResumeState(
                last_generation_id=2,
                candidates_for_next_generation=[f],
                elite_pool_snapshot=[f],
                config_snapshot={"seed": 42},
                seed=42,
            )
            path = mgr.save_resume_state(state, "run_1")
            assert path.exists()

    def test_load_resume_state(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            mgr = CheckpointManager(tmpdir)
            state = ResumeState(last_generation_id=2, seed=42)
            mgr.save_resume_state(state, "run_1")
            loaded = mgr.load_resume_state("run_1")
            assert loaded.last_generation_id == 2
            assert loaded.seed == 42

    def test_load_resume_state_missing_returns_none(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            mgr = CheckpointManager(tmpdir)
            assert mgr.load_resume_state("nonexistent") is None

    def test_checkpoint_no_test_metrics(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            mgr = CheckpointManager(tmpdir)
            f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
            f.test_metrics = {"ic": 0.99}
            result = EvolutionResult(
                generation_state=GenerationState(generation_id=0),
                ranked_candidates=[f],
            )
            path = mgr.save_generation("run_1", 0, result)
            with open(path) as f:
                data = json.load(f)
            # Checkpoints only store IDs, not full metrics
            assert "test_metrics" not in str(data)
