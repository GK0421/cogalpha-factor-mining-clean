"""Population, Generation, and EvolutionState data structures."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from cogalpha.factors.object import FactorObject


@dataclass
class Generation:
    """Represents one generation in the evolution process."""

    generation_id: int
    factors: list[FactorObject] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    # Stats computed post-evaluation
    valid_count: int = 0
    elite_count: int = 0
    avg_train_score: float = 0.0
    best_train_score: float = 0.0
    worst_train_score: float = 0.0
    rejection_reasons: dict = field(default_factory=dict)  # reason -> count

    def add_factor(self, factor: FactorObject) -> None:
        """Add a factor to this generation."""
        self.factors.append(factor)

    def valid_factors(self) -> list[FactorObject]:
        """Return factors that passed quality and leakage."""
        return [f for f in self.factors if f.is_valid()]

    def elite_factors(self) -> list[FactorObject]:
        """Return elite factors."""
        return [f for f in self.factors if f.is_elite()]

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "generation_id": self.generation_id,
            "created_at": self.created_at.isoformat(),
            "factor_count": len(self.factors),
            "valid_count": self.valid_count,
            "elite_count": self.elite_count,
            "avg_train_score": self.avg_train_score,
            "best_train_score": self.best_train_score,
            "worst_train_score": self.worst_train_score,
            "rejection_reasons": self.rejection_reasons,
        }


@dataclass
class Population:
    """Represents the full population across generations."""

    generations: list[Generation] = field(default_factory=list)
    seed: int = 42

    def current_generation(self) -> Optional[Generation]:
        """Return the most recent generation."""
        if not self.generations:
            return None
        return self.generations[-1]

    def all_factors(self) -> list[FactorObject]:
        """Return all factors across all generations."""
        return [f for g in self.generations for f in g.factors]

    def all_valid_factors(self) -> list[FactorObject]:
        """Return all valid factors across all generations."""
        return [f for g in self.generations for f in g.factors if f.is_valid()]

    def add_generation(self, generation: Generation) -> None:
        """Add a new generation."""
        self.generations.append(generation)

    def to_dict(self) -> dict:
        """Serialize summary to dictionary."""
        return {
            "generation_count": len(self.generations),
            "total_factors": len(self.all_factors()),
            "total_valid_factors": len(self.all_valid_factors()),
            "seed": self.seed,
            "generations": [g.to_dict() for g in self.generations],
        }


@dataclass
class EvolutionState:
    """Tracks the full state of an evolution run."""

    run_id: str
    population: Population = field(default_factory=Population)
    elite_pool: list[FactorObject] = field(default_factory=list)
    parent_pool: list[FactorObject] = field(default_factory=list)
    generation: int = 0
    llm_call_count: int = 0
    token_estimate: int = 0
    start_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    end_time: Optional[datetime] = None
    stopped: bool = False
    stop_reason: str = ""
    repeated_oos_access_count: int = 0

    # Config snapshot
    config_hash: str = ""
    data_hash: str = ""

    def record_llm_call(self, tokens_used: int = 0) -> None:
        """Increment LLM call and token counters."""
        self.llm_call_count += 1
        self.token_estimate += tokens_used

    def mark_stopped(self, reason: str) -> None:
        """Mark evolution as stopped with a reason."""
        self.stopped = True
        self.stop_reason = reason
        self.end_time = datetime.now(timezone.utc)

    def wall_time_minutes(self) -> float:
        """Return elapsed wall time in minutes."""
        end = self.end_time or datetime.now(timezone.utc)
        return (end - self.start_time).total_seconds() / 60.0

    def to_dict(self) -> dict:
        """Serialize summary to dictionary."""
        return {
            "run_id": self.run_id,
            "generation": self.generation,
            "llm_call_count": self.llm_call_count,
            "token_estimate": self.token_estimate,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "stopped": self.stopped,
            "stop_reason": self.stop_reason,
            "repeated_oos_access_count": self.repeated_oos_access_count,
            "wall_time_minutes": self.wall_time_minutes(),
            "config_hash": self.config_hash,
            "data_hash": self.data_hash,
            "elite_pool_size": len(self.elite_pool),
            "parent_pool_size": len(self.parent_pool),
            "total_valid_factors": len(self.population.all_valid_factors()),
        }
