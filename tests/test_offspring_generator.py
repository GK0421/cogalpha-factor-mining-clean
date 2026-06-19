"""Tests for OffspringGenerator.

Verify that OffspringGenerator:
- Orchestrates mutation, crossover, validation, deduplication.
- Is seed-reproducible.
- Never reads test_metrics.
"""

import pytest
from cogalpha.evolution.factor_genome import FactorGenome
from cogalpha.evolution.offspring_generator import OffspringGenerator, OffspringGenerationConfig


class TestOffspringGenerator:
    """Test offspring generation pipeline."""

    def test_generate_with_mutation(self):
        config = OffspringGenerationConfig(
            mutation_rate=1.0,
            crossover_rate=0.0,
            max_offspring_per_parent=2,
            max_offspring_total=10,
            seed=1,
        )
        gen = OffspringGenerator(config)
        parents = [FactorGenome(factor_id="p1", expression="size")]
        result = gen.generate(parents, generation_id=1)
        assert len(result.offspring) > 0
        assert result.diagnostics["mutation_count"] > 0
        assert result.diagnostics["crossover_count"] == 0

    def test_generate_with_crossover(self):
        config = OffspringGenerationConfig(
            mutation_rate=0.0,
            crossover_rate=1.0,
            max_offspring_per_parent=2,
            max_offspring_total=10,
            seed=2,
        )
        gen = OffspringGenerator(config)
        parents = [
            FactorGenome(factor_id="p1", expression="rank(roa)"),
            FactorGenome(factor_id="p2", expression="zscore(size)"),
        ]
        result = gen.generate(parents, generation_id=1)
        assert len(result.offspring) > 0
        assert result.diagnostics["crossover_count"] > 0
        assert result.diagnostics["mutation_count"] == 0

    def test_generate_validation_rejects_dangerous(self):
        config = OffspringGenerationConfig(
            mutation_rate=1.0,
            max_offspring_per_parent=5,
            max_offspring_total=10,
            seed=3,
        )
        gen = OffspringGenerator(config)
        parents = [FactorGenome(factor_id="p1", expression="size")]
        result = gen.generate(parents, generation_id=1)
        # Dangerous expressions should be rejected by validator
        for off in result.offspring:
            assert "import" not in off.expression
            assert "exec" not in off.expression
            assert "eval" not in off.expression

    def test_generate_deduplicates_existing(self):
        config = OffspringGenerationConfig(
            mutation_rate=1.0,
            max_offspring_per_parent=5,
            max_offspring_total=10,
            seed=4,
        )
        gen = OffspringGenerator(config)
        parents = [FactorGenome(factor_id="p1", expression="size")]
        existing = {FactorGenome(factor_id="dup", expression="(size) + 1").fingerprint()}
        result = gen.generate(parents, generation_id=1, existing_fingerprints=existing)
        # Some may be rejected as duplicates
        for off in result.offspring:
            assert off.fingerprint() not in existing

    def test_generate_empty_parents(self):
        config = OffspringGenerationConfig(seed=1)
        gen = OffspringGenerator(config)
        result = gen.generate([], generation_id=1)
        assert result.offspring == []
        assert result.diagnostics["parent_count"] == 0

    def test_generate_single_parent_no_crossover(self):
        config = OffspringGenerationConfig(
            crossover_rate=1.0,
            max_offspring_per_parent=2,
            seed=5,
        )
        gen = OffspringGenerator(config)
        parents = [FactorGenome(factor_id="p1", expression="size")]
        result = gen.generate(parents, generation_id=1)
        # Crossover needs 2 parents
        assert result.diagnostics["crossover_count"] == 0

    def test_generate_seed_reproducible(self):
        config = OffspringGenerationConfig(
            mutation_rate=1.0,
            crossover_rate=1.0,
            max_offspring_per_parent=2,
            max_offspring_total=10,
            seed=42,
        )
        gen1 = OffspringGenerator(config)
        gen2 = OffspringGenerator(config)
        parents = [
            FactorGenome(factor_id="p1", expression="rank(roa)"),
            FactorGenome(factor_id="p2", expression="zscore(size)"),
        ]
        r1 = gen1.generate(parents, generation_id=1)
        r2 = gen2.generate(parents, generation_id=1)
        assert len(r1.offspring) == len(r2.offspring)
        for a, b in zip(r1.offspring, r2.offspring):
            assert a.expression == b.expression

    def test_generate_provenance(self):
        config = OffspringGenerationConfig(
            mutation_rate=1.0,
            max_offspring_per_parent=1,
            max_offspring_total=10,
            seed=6,
        )
        gen = OffspringGenerator(config)
        parents = [FactorGenome(factor_id="p1", expression="size")]
        result = gen.generate(parents, generation_id=3)
        assert len(result.offspring) > 0
        off = result.offspring[0]
        assert "parent_ids" in off.metadata
        assert "operator" in off.metadata
        assert "seed" in off.metadata
        assert "source_expression" in off.metadata

    def test_generate_diagnostics_complete(self):
        config = OffspringGenerationConfig(
            mutation_rate=1.0,
            crossover_rate=1.0,
            max_offspring_per_parent=2,
            max_offspring_total=10,
            seed=7,
        )
        gen = OffspringGenerator(config)
        parents = [
            FactorGenome(factor_id="p1", expression="rank(roa)"),
            FactorGenome(factor_id="p2", expression="zscore(size)"),
        ]
        result = gen.generate(parents, generation_id=1)
        diag = result.diagnostics
        assert "generation_id" in diag
        assert "parent_count" in diag
        assert "mutation_count" in diag
        assert "crossover_count" in diag
        assert "valid_offspring_count" in diag
        assert "rejected_count" in diag
        assert "duplicate_count" in diag
        assert "ignored_fields" in diag
        assert "test_metrics" in diag["ignored_fields"]
        assert "parent_ids" in diag
        assert "offspring_ids" in diag
        assert "operator_counts" in diag
        assert "seed" in diag

    def test_generate_max_offspring_total_respected(self):
        config = OffspringGenerationConfig(
            mutation_rate=1.0,
            crossover_rate=1.0,
            max_offspring_per_parent=10,
            max_offspring_total=2,
            seed=8,
        )
        gen = OffspringGenerator(config)
        parents = [
            FactorGenome(factor_id="p1", expression="rank(roa)"),
            FactorGenome(factor_id="p2", expression="zscore(size)"),
        ]
        result = gen.generate(parents, generation_id=1)
        assert len(result.offspring) <= 2

    def test_generate_does_not_use_test_metrics(self):
        config = OffspringGenerationConfig(
            mutation_rate=1.0,
            max_offspring_per_parent=1,
            max_offspring_total=10,
            seed=9,
        )
        gen = OffspringGenerator(config)
        parents = [FactorGenome(factor_id="p1", expression="size")]
        parents[0].metadata = {"test_metrics": {"ic": 0.99}}
        result = gen.generate(parents, generation_id=1)
        assert "test_metrics" in result.diagnostics["ignored_fields"]
        for off in result.offspring:
            assert "test_metrics" not in off.metadata

    def test_generate_rejects_api_key_in_parent_expression(self):
        config = OffspringGenerationConfig(
            mutation_rate=1.0,
            max_offspring_per_parent=1,
            max_offspring_total=10,
            seed=10,
        )
        gen = OffspringGenerator(config)
        parents = [FactorGenome(factor_id="p1", expression="sk-abc1234567890")]
        result = gen.generate(parents, generation_id=1)
        # Offspring from this parent should be rejected by validator
        for off in result.offspring:
            assert "sk-" not in off.expression

    def test_generate_all_offspring_invalid(self):
        config = OffspringGenerationConfig(
            mutation_rate=1.0,
            max_offspring_per_parent=1,
            max_offspring_total=10,
            seed=11,
        )
        gen = OffspringGenerator(config)
        parents = [FactorGenome(factor_id="p1", expression="eval('bad')")]
        result = gen.generate(parents, generation_id=1)
        assert len(result.offspring) == 0
        assert result.diagnostics["valid_offspring_count"] == 0

    def test_generate_parent_missing_expression(self):
        config = OffspringGenerationConfig(
            mutation_rate=1.0,
            max_offspring_per_parent=1,
            max_offspring_total=10,
            seed=12,
        )
        gen = OffspringGenerator(config)
        parents = [FactorGenome(factor_id="p1", expression="")]
        result = gen.generate(parents, generation_id=1)
        assert len(result.offspring) == 0

    def test_generate_existing_fingerprints_cover_all(self):
        config = OffspringGenerationConfig(
            mutation_rate=1.0,
            max_offspring_per_parent=5,
            max_offspring_total=10,
            seed=13,
        )
        gen = OffspringGenerator(config)
        parents = [FactorGenome(factor_id="p1", expression="size")]
        # Generate once, then pass fingerprints as existing
        r1 = gen.generate(parents, generation_id=1)
        if r1.offspring:
            existing = {o.fingerprint() for o in r1.offspring}
            r2 = gen.generate(parents, generation_id=1, existing_fingerprints=existing)
            for o in r2.offspring:
                assert o.fingerprint() not in existing

    def test_generate_offspring_deduplicated_within_batch(self):
        config = OffspringGenerationConfig(
            mutation_rate=1.0,
            max_offspring_per_parent=10,
            max_offspring_total=50,
            seed=14,
        )
        gen = OffspringGenerator(config)
        parents = [FactorGenome(factor_id="p1", expression="size")]
        result = gen.generate(parents, generation_id=1)
        fps = [o.fingerprint() for o in result.offspring]
        assert len(fps) == len(set(fps))  # No duplicates within batch

    def test_generate_zero_mutation_and_crossover(self):
        config = OffspringGenerationConfig(
            mutation_rate=0.0,
            crossover_rate=0.0,
            max_offspring_per_parent=2,
            max_offspring_total=10,
            seed=15,
        )
        gen = OffspringGenerator(config)
        parents = [
            FactorGenome(factor_id="p1", expression="rank(roa)"),
            FactorGenome(factor_id="p2", expression="zscore(size)"),
        ]
        result = gen.generate(parents, generation_id=1)
        assert len(result.offspring) == 0
