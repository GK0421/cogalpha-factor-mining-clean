"""Tests for population, generation, and evolution state data structures."""

import pytest
from datetime import datetime, timezone

from cogalpha.factors.object import FactorObject
from cogalpha.evolution.population import Generation, Population, EvolutionState


class TestFactorObjectExtended:
    """Test FactorObject Stage 3 extended fields."""

    def test_extended_fields_default(self):
        f = FactorObject(factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="c")
        assert f.generation == 0
        assert f.parent_ids == []
        assert f.operation_type == "initial"
        assert f.quality_status == "pending"
        assert f.leakage_status == "pending"
        assert f.train_metrics == {}
        assert f.test_metrics == {}
        assert f.rank_score == 0.0
        assert f.similarity_group == -1

    def test_code_hash_auto_generated(self):
        f = FactorObject(factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="def foo(): pass")
        assert f.code_hash != ""
        assert len(f.code_hash) == 16

    def test_train_metrics_back_compat(self):
        f = FactorObject(
            factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="c",
            metrics={"ic": 0.1, "rankic": 0.2}
        )
        assert f.train_metrics == {"ic": 0.1, "rankic": 0.2}

    def test_is_valid(self):
        f = FactorObject(factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="c")
        assert f.is_valid() is True
        f.status = "invalid"
        assert f.is_valid() is False

    def test_is_elite(self):
        f = FactorObject(factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="c")
        assert f.is_elite() is False
        f.status = "elite"
        assert f.is_elite() is True

    def test_train_ic_and_rank_ic(self):
        f = FactorObject(
            factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="c",
            train_metrics={"ic": 0.15, "rankic": 0.25}
        )
        assert f.train_ic() == 0.15
        assert f.train_rank_ic() == 0.25

    def test_to_dict_roundtrip(self):
        f = FactorObject(
            factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="c",
            generation=2, parent_ids=["p1"], operation_type="mutation",
            train_metrics={"ic": 0.1}, rank_score=0.5
        )
        d = f.to_dict()
        assert d["generation"] == 2
        assert d["parent_ids"] == ["p1"]
        assert d["operation_type"] == "mutation"
        assert d["train_metrics"] == {"ic": 0.1}
        assert d["rank_score"] == 0.5

    def test_leakage_invalidates(self):
        f = FactorObject(factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="c")
        f.leakage_status = "failed"
        assert f.is_valid() is False

    def test_quality_failed_invalidates(self):
        f = FactorObject(factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="c")
        f.quality_status = "failed"
        assert f.is_valid() is False


class TestGeneration:
    """Test Generation data structure."""

    def test_add_factor(self):
        g = Generation(generation_id=0)
        f = FactorObject(factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="c")
        g.add_factor(f)
        assert len(g.factors) == 1
        assert g.factors[0].factor_id == "f1"

    def test_valid_factors(self):
        g = Generation(generation_id=0)
        f1 = FactorObject(factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="c", status="elite")
        f2 = FactorObject(factor_id="f2", agent_id="a1", mode="test", raw_response="r", raw_code="c", status="invalid")
        g.add_factor(f1)
        g.add_factor(f2)
        valid = g.valid_factors()
        assert len(valid) == 1
        assert valid[0].factor_id == "f1"

    def test_elite_factors(self):
        g = Generation(generation_id=1)
        f1 = FactorObject(factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="c", status="elite")
        f2 = FactorObject(factor_id="f2", agent_id="a1", mode="test", raw_response="r", raw_code="c", status="valid")
        g.add_factor(f1)
        g.add_factor(f2)
        elite = g.elite_factors()
        assert len(elite) == 1
        assert elite[0].factor_id == "f1"

    def test_to_dict(self):
        g = Generation(generation_id=2, valid_count=3, elite_count=1, avg_train_score=0.4)
        d = g.to_dict()
        assert d["generation_id"] == 2
        assert d["valid_count"] == 3
        assert d["elite_count"] == 1
        assert d["avg_train_score"] == 0.4


class TestPopulation:
    """Test Population data structure."""

    def test_current_generation(self):
        pop = Population(seed=42)
        assert pop.current_generation() is None
        g0 = Generation(generation_id=0)
        pop.add_generation(g0)
        assert pop.current_generation().generation_id == 0
        g1 = Generation(generation_id=1)
        pop.add_generation(g1)
        assert pop.current_generation().generation_id == 1

    def test_all_factors(self):
        pop = Population()
        g0 = Generation(generation_id=0)
        g0.add_factor(FactorObject(factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="c"))
        g1 = Generation(generation_id=1)
        g1.add_factor(FactorObject(factor_id="f2", agent_id="a1", mode="test", raw_response="r", raw_code="c"))
        pop.add_generation(g0)
        pop.add_generation(g1)
        assert len(pop.all_factors()) == 2

    def test_all_valid_factors(self):
        pop = Population()
        g0 = Generation(generation_id=0)
        g0.add_factor(FactorObject(factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="c", status="elite"))
        g0.add_factor(FactorObject(factor_id="f2", agent_id="a1", mode="test", raw_response="r", raw_code="c", status="invalid"))
        pop.add_generation(g0)
        assert len(pop.all_valid_factors()) == 1

    def test_to_dict(self):
        pop = Population(seed=42)
        g0 = Generation(generation_id=0)
        g0.add_factor(FactorObject(factor_id="f1", agent_id="a1", mode="test", raw_response="r", raw_code="c"))
        pop.add_generation(g0)
        d = pop.to_dict()
        assert d["generation_count"] == 1
        assert d["total_factors"] == 1
        assert d["seed"] == 42


class TestEvolutionState:
    """Test EvolutionState tracking."""

    def test_initial_state(self):
        state = EvolutionState(run_id="run_001")
        assert state.generation == 0
        assert state.llm_call_count == 0
        assert state.token_estimate == 0
        assert state.stopped is False
        assert state.stop_reason == ""
        assert state.repeated_oos_access_count == 0

    def test_record_llm_call(self):
        state = EvolutionState(run_id="run_001")
        state.record_llm_call(tokens_used=100)
        assert state.llm_call_count == 1
        assert state.token_estimate == 100
        state.record_llm_call(tokens_used=50)
        assert state.llm_call_count == 2
        assert state.token_estimate == 150

    def test_mark_stopped(self):
        state = EvolutionState(run_id="run_001")
        state.mark_stopped("max_generations_reached")
        assert state.stopped is True
        assert state.stop_reason == "max_generations_reached"
        assert state.end_time is not None

    def test_wall_time_minutes(self):
        state = EvolutionState(run_id="run_001")
        import time
        time.sleep(0.1)
        minutes = state.wall_time_minutes()
        assert minutes >= 0.0
        assert minutes < 1.0  # Should be very small

    def test_to_dict(self):
        state = EvolutionState(run_id="run_001")
        state.record_llm_call(tokens_used=200)
        state.generation = 2
        d = state.to_dict()
        assert d["run_id"] == "run_001"
        assert d["generation"] == 2
        assert d["llm_call_count"] == 1
        assert d["token_estimate"] == 200
        assert d["stopped"] is False
        assert d["stop_reason"] == ""
        assert "wall_time_minutes" in d
