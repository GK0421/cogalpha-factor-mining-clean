"""Generation config for iterative evolution runner."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from cogalpha.evolution.parent_selector import ParentSelector


@dataclass
class GenerationConfig:
    """Unified configuration for the generation runner."""

    max_generations: int = 3
    elite_size: int = 5
    parent_count: int = 4
    ranking_metric: str = "train_ic"
    maximize: bool = True
    parent_selection_strategy: str = "weighted_random"
    enable_train_evaluation: bool = True
    enable_offspring_generation: bool = True
    mutation_rate: float = 0.7
    crossover_rate: float = 0.3
    max_offspring_per_parent: int = 3
    max_offspring_total: int = 20
    seed: int | None = 42
    evaluation_seed: int | None = 42
    stop_if_no_improvement_rounds: int | None = None
    min_improvement: float = 0.0
    variable_pool: list[str] = field(default_factory=lambda: [
        "size", "lev", "roa", "growth", "turnover", "bm", "tobin_q", "momentum", "volatility"
    ])
    constant_pool: list[float] = field(default_factory=lambda: [-2.0, -1.0, -0.5, 0.5, 1.0, 2.0])

    def validate(self) -> None:
        """Validate config values."""
        if self.max_generations < 0:
            raise ValueError("max_generations must be >= 0")
        if self.elite_size < 0:
            raise ValueError("elite_size must be >= 0")
        if self.parent_count < 0:
            raise ValueError("parent_count must be >= 0")
        if self.max_offspring_total < 0:
            raise ValueError("max_offspring_total must be >= 0")
        if not (0.0 <= self.mutation_rate <= 1.0):
            raise ValueError("mutation_rate must be in [0, 1]")
        if not (0.0 <= self.crossover_rate <= 1.0):
            raise ValueError("crossover_rate must be in [0, 1]")
        if self.ranking_metric not in ("train_ic", "train_rank_ic", "train_ir", "rank_score"):
            raise ValueError(f"Unsupported ranking_metric: {self.ranking_metric}")
        valid_strategies = ["top_k", "tournament", "weighted_random", "diversity_aware"]
        if self.parent_selection_strategy not in valid_strategies:
            raise ValueError(f"parent_selection_strategy must be one of {valid_strategies}")

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dict."""
        return {
            "max_generations": self.max_generations,
            "elite_size": self.elite_size,
            "parent_count": self.parent_count,
            "ranking_metric": self.ranking_metric,
            "maximize": self.maximize,
            "parent_selection_strategy": self.parent_selection_strategy,
            "enable_train_evaluation": self.enable_train_evaluation,
            "enable_offspring_generation": self.enable_offspring_generation,
            "mutation_rate": self.mutation_rate,
            "crossover_rate": self.crossover_rate,
            "max_offspring_per_parent": self.max_offspring_per_parent,
            "max_offspring_total": self.max_offspring_total,
            "seed": self.seed,
            "evaluation_seed": self.evaluation_seed,
            "stop_if_no_improvement_rounds": self.stop_if_no_improvement_rounds,
            "min_improvement": self.min_improvement,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GenerationConfig":
        """Restore from dict."""
        # Filter to only known fields
        known = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in known}
        return cls(**filtered)
