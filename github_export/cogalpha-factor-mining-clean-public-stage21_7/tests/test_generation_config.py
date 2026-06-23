"""Tests for generation config.

Verify validation and serialization of GenerationConfig.
"""

import pytest
from cogalpha.evolution.generation_config import GenerationConfig


class TestGenerationConfig:
    """Test generation config."""

    def test_defaults(self):
        cfg = GenerationConfig()
        assert cfg.max_generations == 3
        assert cfg.elite_size == 5

    def test_validate_passes(self):
        cfg = GenerationConfig()
        cfg.validate()  # Should not raise

    def test_validate_negative_max_generations(self):
        cfg = GenerationConfig(max_generations=-1)
        with pytest.raises(ValueError):
            cfg.validate()

    def test_validate_negative_elite_size(self):
        cfg = GenerationConfig(elite_size=-1)
        with pytest.raises(ValueError):
            cfg.validate()

    def test_validate_negative_parent_count(self):
        cfg = GenerationConfig(parent_count=-1)
        with pytest.raises(ValueError):
            cfg.validate()

    def test_validate_negative_max_offspring_total(self):
        cfg = GenerationConfig(max_offspring_total=-1)
        with pytest.raises(ValueError):
            cfg.validate()

    def test_validate_mutation_rate_out_of_range(self):
        cfg = GenerationConfig(mutation_rate=1.5)
        with pytest.raises(ValueError):
            cfg.validate()

    def test_validate_crossover_rate_out_of_range(self):
        cfg = GenerationConfig(crossover_rate=-0.1)
        with pytest.raises(ValueError):
            cfg.validate()

    def test_validate_invalid_ranking_metric(self):
        cfg = GenerationConfig(ranking_metric="invalid")
        with pytest.raises(ValueError):
            cfg.validate()

    def test_validate_invalid_parent_strategy(self):
        cfg = GenerationConfig(parent_selection_strategy="invalid")
        with pytest.raises(ValueError):
            cfg.validate()

    def test_to_dict(self):
        cfg = GenerationConfig(max_generations=5, seed=123)
        d = cfg.to_dict()
        assert d["max_generations"] == 5
        assert d["seed"] == 123

    def test_from_dict(self):
        d = {"max_generations": 10, "seed": 99}
        cfg = GenerationConfig.from_dict(d)
        assert cfg.max_generations == 10
        assert cfg.seed == 99

    def test_from_dict_ignores_unknown_keys(self):
        d = {"max_generations": 5, "unknown_key": "value"}
        cfg = GenerationConfig.from_dict(d)
        assert cfg.max_generations == 5

    def test_zero_values_valid(self):
        cfg = GenerationConfig(max_generations=0, elite_size=0, parent_count=0, max_offspring_total=0)
        cfg.validate()
