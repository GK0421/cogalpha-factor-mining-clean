"""Leakage prevention tests for the entire evolution pipeline.

Verify that test_metrics never affect any stage of evolution.
"""

import pytest
from cogalpha.evaluation.evaluation_contract import EvaluationContract
from cogalpha.evaluation.evaluation_result import EvaluationResult
from cogalpha.evaluation.candidate_update import apply_evaluation_result
from cogalpha.factors.object import FactorObject
from cogalpha.factors.ranking import FactorRanker
from cogalpha.evolution.elite_pool import ElitePool
from cogalpha.evolution.parent_selector import ParentSelector
from cogalpha.evolution.factor_genome import FactorGenome
from cogalpha.evolution.mutation_operator import MutationOperator
from cogalpha.evolution.crossover_operator import CrossoverOperator
from cogalpha.evolution.offspring_generator import OffspringGenerator
from cogalpha.evolution.checkpoint import CheckpointManager
from cogalpha.evolution.audit_export import AuditExporter
from cogalpha.evolution.generation_report import GenerationRunResult


class TestLeakagePrevention:
    """Test that test_metrics never leak into any pipeline stage."""

    def _make_factor(self, ic=0.1, test_ic=0.99):
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="rank(size)")
        f.train_metrics = {"ic": ic}
        f.test_metrics = {"ic": test_ic}
        return f

    def test_evaluation_rejects_test_metrics_output(self):
        contract = EvaluationContract()
        with pytest.raises(ValueError):
            contract.validate_metrics_output({"test_metrics": {}})

    def test_candidate_with_test_metrics_does_not_affect_evaluation(self):
        f = self._make_factor(ic=0.1, test_ic=0.99)
        contract = EvaluationContract()
        sanitized = contract.sanitize_candidate(f)
        assert sanitized.test_metrics == {}
        assert f.test_metrics == {"ic": 0.99}  # original unchanged

    def test_candidate_with_test_metrics_does_not_affect_ranking(self):
        f1 = self._make_factor(ic=0.2, test_ic=0.99)
        f2 = self._make_factor(ic=0.1, test_ic=0.99)
        f2.factor_id = "f2"
        ranker = FactorRanker()
        ranked = ranker.rank([f1, f2])
        assert ranked[0].factor_id == "f1"  # higher train ic wins

    def test_candidate_with_test_metrics_does_not_affect_elite_pool(self):
        pool = ElitePool(top_k=2)
        f1 = self._make_factor(ic=0.2, test_ic=0.99)
        f2 = self._make_factor(ic=0.1, test_ic=0.99)
        f2.factor_id = "f2"
        pool.update([f1, f2])
        assert pool.get_elites()[0].factor_id == "f1"

    def test_candidate_with_test_metrics_does_not_affect_parent_selection(self):
        selector = ParentSelector(strategy="top_k")
        f1 = self._make_factor(ic=0.2, test_ic=0.99)
        f2 = self._make_factor(ic=0.1, test_ic=0.99)
        f2.factor_id = "f2"
        parents = selector.select([f1, f2], pool_size=2)
        assert parents[0].factor_id == "f1"

    def test_candidate_with_test_metrics_does_not_affect_offspring_generation(self):
        f = self._make_factor(ic=0.1, test_ic=0.99)
        genome = FactorGenome.from_factor(f)
        assert "test_metrics" not in genome.metadata

    def test_mutation_does_not_use_test_metrics(self):
        mutator = MutationOperator()
        parent = FactorGenome(factor_id="p1", expression="size")
        parent.metadata = {"test_metrics": {"ic": 0.99}}
        children = mutator.mutate(parent)
        for c in children:
            assert "test_metrics" not in c.metadata

    def test_crossover_does_not_use_test_metrics(self):
        crosser = CrossoverOperator()
        p1 = FactorGenome(factor_id="a", expression="rank(roa)")
        p1.metadata = {"test_metrics": {"ic": 0.99}}
        p2 = FactorGenome(factor_id="b", expression="zscore(size)")
        children = crosser.crossover(p1, p2)
        for c in children:
            assert "test_metrics" not in c.metadata

    def test_offspring_generator_ignores_test_metrics(self):
        gen = OffspringGenerator()
        parent = FactorGenome(factor_id="p1", expression="size")
        parent.metadata = {"test_metrics": {"ic": 0.99}}
        result = gen.generate([parent], generation_id=1)
        assert "test_metrics" in result.diagnostics.get("ignored_fields", [])

    def test_checkpoint_does_not_save_test_metrics(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            mgr = CheckpointManager(tmpdir)
            f = self._make_factor(ic=0.1, test_ic=0.99)
            from cogalpha.evolution.evolution_result import EvolutionResult
            from cogalpha.evolution.generation_state import GenerationState
            result = EvolutionResult(
                generation_state=GenerationState(generation_id=0),
                ranked_candidates=[f],
            )
            path = mgr.save_generation("run_1", 0, result)
            import json
            with open(path) as fh:
                data = json.load(fh)
            assert "test_metrics" not in str(data)

    def test_audit_export_does_not_save_test_metrics(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            exporter = AuditExporter(tmpdir)
            f = self._make_factor(ic=0.1, test_ic=0.99)
            result = GenerationRunResult(final_elite=[f])
            path = exporter.export_best_factors(result, "run_1")
            with open(path) as fh:
                content = fh.read()
            assert "test_metrics" not in content

    def test_apply_evaluation_result_clears_test_metrics(self):
        f = self._make_factor(ic=0.1, test_ic=0.99)
        result = EvaluationResult(factor_id="f1", train_metrics={"train_ic": 0.1})
        updated = apply_evaluation_result(f, result)
        assert updated.test_metrics == {}

    def test_generation_runner_ignores_test_metrics(self):
        from cogalpha.evolution.generation_config import GenerationConfig
        from cogalpha.evolution.generation_runner import GenerationRunner
        f1 = self._make_factor(ic=0.2, test_ic=0.99)
        f2 = self._make_factor(ic=0.1, test_ic=0.99)
        f2.factor_id = "f2"
        cfg = GenerationConfig(max_generations=1, seed=42)
        runner = GenerationRunner(config=cfg)
        result = runner.run([f1, f2])
        assert result.run_diagnostics.get("ignored_fields", []) == ["test_metrics"]

    def test_e2e_test_metrics_pollution_does_not_change_best_factor(self):
        from cogalpha.evolution.generation_config import GenerationConfig
        from cogalpha.evolution.generation_runner import GenerationRunner
        f1 = self._make_factor(ic=0.2, test_ic=0.99)
        f2 = self._make_factor(ic=0.1, test_ic=0.99)
        f2.factor_id = "f2"
        cfg = GenerationConfig(max_generations=1, seed=42)
        r1 = GenerationRunner(config=cfg).run([f1, f2])
        # Swap test metrics
        f1.test_metrics = {"ic": 0.01}
        f2.test_metrics = {"ic": 0.99}
        r2 = GenerationRunner(config=cfg).run([f1, f2])
        assert r1.best_factor.factor_id == r2.best_factor.factor_id

    def test_e2e_no_test_metrics_in_run_result(self):
        from cogalpha.evolution.generation_config import GenerationConfig
        from cogalpha.evolution.generation_runner import GenerationRunner
        f = self._make_factor(ic=0.1, test_ic=0.99)
        cfg = GenerationConfig(max_generations=1, seed=42)
        result = GenerationRunner(config=cfg).run([f])
        for gen in result.generations:
            for cand in gen.ranked_candidates:
                assert cand.test_metrics == {}

    def test_validator_rejects_test_metrics_reference(self):
        from cogalpha.evolution.offspring_validation import OffspringValidator
        validator = OffspringValidator()
        genome = FactorGenome(factor_id="f1", expression="test_metrics['ic']")
        result = validator.validate(genome)
        assert not result.is_valid

    def test_contract_detects_test_score(self):
        contract = EvaluationContract()
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
        f.test_score = 0.99
        assert "test_score" in contract.ignored_fields(f)

    def test_contract_detects_holdout_metrics(self):
        contract = EvaluationContract()
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
        f.holdout_metrics = {"ic": 0.5}
        assert "holdout_metrics" in contract.ignored_fields(f)

    def test_contract_detects_holdout_score(self):
        contract = EvaluationContract()
        f = FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="c")
        f.holdout_score = 0.5
        assert "holdout_score" in contract.ignored_fields(f)
