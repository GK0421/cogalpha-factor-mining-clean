"""Tests for the evolution loop orchestrator.

All tests verify that:
- EvolutionLoop uses train_metrics only.
- test_metrics are explicitly ignored even if present.
- Same seed yields reproducible results.
"""

import pytest
import math
from cogalpha.factors.object import FactorObject
from cogalpha.evolution.evolution_loop import EvolutionLoop, EvolutionLoopConfig
from cogalpha.evolution.evolution_result import EvolutionResult
from cogalpha.evolution.generation_state import GenerationState


def _make_factor(factor_id, ic=0.0, rankic=0.0, similarity_group=-1,
                 leakage="pending", status="valid", generation=0):
    f = FactorObject(
        factor_id=factor_id,
        agent_id="a1",
        mode="test",
        raw_response="r",
        raw_code=f"def {factor_id}(): pass",
        leakage_status=leakage,
        status=status,
        generation=generation,
        similarity_group=similarity_group,
    )
    f.train_metrics = {"ic": ic, "rankic": rankic}
    # test_metrics are high to detect if they are ever read
    f.test_metrics = {"ic": 0.99, "rankic": 0.99}
    return f


class TestEvolutionLoopSingleGeneration:

    def test_single_generation_runs(self):
        loop = EvolutionLoop()
        candidates = [
            _make_factor("f1", ic=0.30),
            _make_factor("f2", ic=0.20),
            _make_factor("f3", ic=0.10),
        ]
        result = loop.run_single_generation(candidates)
        assert isinstance(result, EvolutionResult)
        assert len(result.ranked_candidates) == 3
        assert result.ranked_candidates[0].factor_id == "f1"
        assert len(result.elite_factors) > 0
        assert len(result.selected_parents) > 0
        assert isinstance(result.generation_state, GenerationState)
        assert result.diagnostics["number_of_valid_candidates"] == 3

    def test_multiple_generations_runs_minimal(self):
        loop = EvolutionLoop()
        candidates = [
            _make_factor("f1", ic=0.30),
            _make_factor("f2", ic=0.20),
        ]
        results = loop.run(candidates, generations=2)
        assert len(results) == 2
        for r in results:
            assert isinstance(r, EvolutionResult)
            assert len(r.ranked_candidates) == 2

    def test_evolution_loop_uses_train_metrics_only(self):
        loop = EvolutionLoop()
        candidates = [
            _make_factor("f1", ic=0.10),
        ]
        result = loop.run_single_generation(candidates)
        # If test_metrics were used, rank_score would be much higher
        score = result.ranked_candidates[0].rank_score
        assert score < 0.9  # test_metrics have 0.99, so this proves train was used

    def test_test_metrics_pollution_does_not_change_result(self):
        loop = EvolutionLoop()
        f1 = _make_factor("f1", ic=0.30)
        f2 = _make_factor("f2", ic=0.20)
        # High test_metrics on f2 — should NOT affect ranking
        f2.test_metrics = {"ic": 0.99, "rankic": 0.99}
        result = loop.run_single_generation([f1, f2])
        ranked = result.ranked_candidates
        assert ranked[0].factor_id == "f1"  # f1 has higher train ic

    def test_same_seed_reproducible(self):
        config = EvolutionLoopConfig(seed=42, parent_selection_strategy="weighted_random")
        loop1 = EvolutionLoop(config)
        loop2 = EvolutionLoop(config)
        candidates = [
            _make_factor("f1", ic=0.30),
            _make_factor("f2", ic=0.20),
            _make_factor("f3", ic=0.10),
        ]
        r1 = loop1.run_single_generation(candidates)
        r2 = loop2.run_single_generation(candidates)
        ids1 = [p.factor_id for p in r1.selected_parents]
        ids2 = [p.factor_id for p in r2.selected_parents]
        assert ids1 == ids2

    def test_different_seed_can_change_parent_selection(self):
        # weighted_random is the most likely to vary with seed
        loop1 = EvolutionLoop(EvolutionLoopConfig(seed=1, parent_selection_strategy="weighted_random"))
        loop2 = EvolutionLoop(EvolutionLoopConfig(seed=2, parent_selection_strategy="weighted_random"))
        candidates = [
            _make_factor("f1", ic=0.30),
            _make_factor("f2", ic=0.25),
            _make_factor("f3", ic=0.20),
            _make_factor("f4", ic=0.15),
        ]
        r1 = loop1.run_single_generation(candidates)
        r2 = loop2.run_single_generation(candidates)
        ids1 = [p.factor_id for p in r1.selected_parents]
        ids2 = [p.factor_id for p in r2.selected_parents]
        # They may or may not differ, but we at least verify they are non-empty
        assert len(ids1) > 0
        assert len(ids2) > 0

    def test_empty_candidates(self):
        loop = EvolutionLoop()
        result = loop.run_single_generation([])
        assert result.ranked_candidates == []
        assert result.elite_factors == []
        assert result.selected_parents == []
        assert "No candidates provided" in str(result.generation_state.warnings)

    def test_missing_train_metric(self):
        loop = EvolutionLoop()
        f = FactorObject(
            factor_id="f_missing",
            agent_id="a1",
            mode="test",
            raw_response="r",
            raw_code="def f_missing(): pass",
        )
        f.train_metrics = {}  # missing all metrics
        result = loop.run_single_generation([f])
        # Should not crash, score should be 0 or very low
        score = result.ranked_candidates[0].rank_score
        assert score >= 0.0

    def test_nan_metric_handling(self):
        loop = EvolutionLoop()
        f = _make_factor("f_nan", ic=0.20)
        f.train_metrics = {"ic": math.nan, "rankic": 0.10}
        result = loop.run_single_generation([f])
        score = result.ranked_candidates[0].rank_score
        assert score >= 0.0  # NaN handled gracefully

    def test_tie_breaker_stable(self):
        loop = EvolutionLoop()
        f1 = _make_factor("f1", ic=0.20)
        f2 = _make_factor("f2", ic=0.20)
        result1 = loop.run_single_generation([f1, f2])
        result2 = loop.run_single_generation([f1, f2])
        ids1 = [c.factor_id for c in result1.ranked_candidates]
        ids2 = [c.factor_id for c in result2.ranked_candidates]
        assert ids1 == ids2

    def test_candidates_less_than_elite_size(self):
        loop = EvolutionLoop(EvolutionLoopConfig(elite_size=10))
        candidates = [_make_factor("f1", ic=0.30)]
        result = loop.run_single_generation(candidates)
        assert len(result.elite_factors) == 1

    def test_candidates_less_than_parent_count(self):
        loop = EvolutionLoop(EvolutionLoopConfig(parent_count=10))
        candidates = [_make_factor("f1", ic=0.30)]
        result = loop.run_single_generation(candidates)
        assert len(result.selected_parents) == 1

    def test_invalid_parent_strategy(self):
        with pytest.raises(ValueError):
            loop = EvolutionLoop(EvolutionLoopConfig(parent_selection_strategy="unknown"))
            candidates = [_make_factor("f1", ic=0.30)]
            loop.run_single_generation(candidates)

    def test_zero_elite_size(self):
        loop = EvolutionLoop(EvolutionLoopConfig(elite_size=0))
        candidates = [_make_factor("f1", ic=0.30)]
        result = loop.run_single_generation(candidates)
        assert len(result.elite_factors) == 0

    def test_zero_parent_count(self):
        loop = EvolutionLoop(EvolutionLoopConfig(parent_count=0))
        candidates = [_make_factor("f1", ic=0.30)]
        result = loop.run_single_generation(candidates)
        assert len(result.selected_parents) == 0

    def test_generation_state_contains_audit_fields(self):
        loop = EvolutionLoop()
        candidates = [_make_factor("f1", ic=0.30)]
        result = loop.run_single_generation(candidates, generation_id=7)
        state = result.generation_state
        assert state.generation_id == 7
        assert state.candidate_count == 1
        assert state.ranked_count == 1
        assert state.elite_count >= 0
        assert state.selected_parent_count >= 0
        assert state.seed == 42
        assert "elite_size" in state.config_snapshot

    def test_diagnostics_contains_selected_ids(self):
        loop = EvolutionLoop()
        candidates = [_make_factor("f1", ic=0.30), _make_factor("f2", ic=0.20)]
        result = loop.run_single_generation(candidates)
        diag = result.diagnostics
        assert "elite_ids" in diag
        assert "selected_parent_ids" in diag
        assert "ignored_fields" in diag
        assert "test_metrics" in diag["ignored_fields"]
        assert "skipped_candidates" in diag

    def test_diagnostics_skips_invalid(self):
        loop = EvolutionLoop()
        f_valid = _make_factor("f_valid", ic=0.30, status="valid")
        f_invalid = _make_factor("f_invalid", ic=0.50, status="invalid")
        result = loop.run_single_generation([f_valid, f_invalid])
        diag = result.diagnostics
        assert diag["number_of_valid_candidates"] == 1
        assert diag["number_of_invalid_candidates"] == 1
        skipped_ids = [s["factor_id"] for s in diag["skipped_candidates"]]
        assert "f_invalid" in skipped_ids

    def test_reset_clears_elite_pool(self):
        loop = EvolutionLoop()
        candidates = [_make_factor("f1", ic=0.30)]
        loop.run_single_generation(candidates)
        assert len(loop._elite_pool.get_elites()) > 0
        loop.reset()
        assert len(loop._elite_pool.get_elites()) == 0
        assert loop._generation_counter == 0

    def test_negative_metric_handling(self):
        loop = EvolutionLoop()
        f = _make_factor("f_neg", ic=-0.20, rankic=-0.10)
        result = loop.run_single_generation([f])
        score = result.ranked_candidates[0].rank_score
        assert score >= 0.0  # normalization handles negatives

    def test_non_numeric_metric_handling(self):
        loop = EvolutionLoop()
        f = _make_factor("f_str", ic=0.20)
        f.train_metrics = {"ic": "bad_value", "rankic": 0.10}
        # This will raise TypeError during normalization, but loop should handle gracefully
        # FactorRanker._normalize uses min() on list which may fail with non-numeric
        # Let's verify it doesn't crash or returns a reasonable fallback
        result = loop.run_single_generation([f])
        # The score might be 0 due to exception handling, but loop shouldn't crash
        assert isinstance(result, EvolutionResult)
