"""End-to-end tests for the evolution engine.

Verify that the full pipeline works from raw candidates to final elite.
"""

import pytest
from cogalpha.factors.object import FactorObject
from cogalpha.evolution.generation_config import GenerationConfig
from cogalpha.evolution.generation_runner import GenerationRunner
from cogalpha.cli.evolve import run_train_only_evolution


def _make_candidates(count=4):
    return [
        FactorObject(
            factor_id=f"f{i}",
            agent_id="a",
            mode="test",
            raw_response="r",
            raw_code=f"rank(size) + {i}",
        )
        for i in range(count)
    ]


class TestEndToEndEvolution:
    """Test end-to-end evolution."""

    def test_generation_runner_runs(self):
        cfg = GenerationConfig(max_generations=2, seed=42)
        runner = GenerationRunner(config=cfg)
        candidates = _make_candidates(4)
        result = runner.run(candidates)
        assert len(result.generations) > 0

    def test_generation_runner_produces_elite(self):
        cfg = GenerationConfig(max_generations=2, seed=42)
        runner = GenerationRunner(config=cfg)
        result = runner.run(_make_candidates(4))
        assert len(result.final_elite) > 0

    def test_generation_runner_best_factor(self):
        cfg = GenerationConfig(max_generations=2, seed=42)
        runner = GenerationRunner(config=cfg)
        result = runner.run(_make_candidates(4))
        assert result.best_factor is not None

    def test_generation_runner_audit_trail(self):
        cfg = GenerationConfig(max_generations=2, seed=42)
        runner = GenerationRunner(config=cfg)
        result = runner.run(_make_candidates(4))
        assert len(result.audit_trail) > 0

    def test_generation_runner_seed_reproducible(self):
        cfg = GenerationConfig(max_generations=2, seed=42)
        r1 = GenerationRunner(config=cfg).run(_make_candidates(4))
        r2 = GenerationRunner(config=cfg).run(_make_candidates(4))
        assert len(r1.generations) == len(r2.generations)

    def test_public_api_runs(self):
        candidates = _make_candidates(4)
        result = run_train_only_evolution(candidates, config=GenerationConfig(max_generations=2))
        assert len(result.generations) > 0

    def test_zero_generations(self):
        cfg = GenerationConfig(max_generations=0, seed=42)
        runner = GenerationRunner(config=cfg)
        result = runner.run(_make_candidates(4))
        assert len(result.generations) == 0

    def test_no_improvement_termination(self):
        cfg = GenerationConfig(
            max_generations=10,
            stop_if_no_improvement_rounds=1,
            min_improvement=0.01,
            seed=42,
        )
        runner = GenerationRunner(config=cfg)
        result = runner.run(_make_candidates(4))
        assert len(result.generations) < 10 or result.run_diagnostics.get("termination_reason", "").startswith("no improvement")

    def test_offspring_generation_enabled(self):
        cfg = GenerationConfig(
            max_generations=2,
            enable_offspring_generation=True,
            seed=42,
        )
        runner = GenerationRunner(config=cfg)
        result = runner.run(_make_candidates(4))
        # At least one generation should have offspring
        has_offspring = any(len(g.offspring_candidates) > 0 for g in result.generations)
        assert has_offspring

    def test_offspring_generation_disabled(self):
        cfg = GenerationConfig(
            max_generations=2,
            enable_offspring_generation=False,
            seed=42,
        )
        runner = GenerationRunner(config=cfg)
        result = runner.run(_make_candidates(4))
        for g in result.generations:
            assert len(g.offspring_candidates) == 0

    def test_train_evaluation_disabled(self):
        cfg = GenerationConfig(
            max_generations=2,
            enable_train_evaluation=False,
            seed=42,
        )
        runner = GenerationRunner(config=cfg)
        result = runner.run(_make_candidates(4))
        assert len(result.generations) > 0

    def test_e2e_no_test_metrics_in_run_result(self):
        candidates = _make_candidates(4)
        for c in candidates:
            c.test_metrics = {"ic": 0.99}
        result = run_train_only_evolution(candidates, config=GenerationConfig(max_generations=2))
        assert result.run_diagnostics.get("ignored_fields", []) == ["test_metrics"]

    def test_e2e_test_metrics_pollution_does_not_change_best_factor(self):
        candidates = _make_candidates(4)
        result1 = run_train_only_evolution(candidates, config=GenerationConfig(max_generations=2, seed=42))
        for c in candidates:
            c.test_metrics = {"ic": 0.99}
        result2 = run_train_only_evolution(candidates, config=GenerationConfig(max_generations=2, seed=42))
        assert result1.best_factor is not None
        assert result2.best_factor is not None
        assert result1.best_factor.factor_id == result2.best_factor.factor_id
