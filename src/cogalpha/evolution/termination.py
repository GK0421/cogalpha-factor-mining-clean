"""Termination conditions for the generation runner."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class TerminationResult:
    """Result of a termination check."""

    should_stop: bool
    reason: str = ""
    diagnostics: dict[str, Any] | None = None


class MaxGenerationTerminator:
    """Stop when max generations reached."""

    def __init__(self, max_generations: int):
        self.max_generations = max_generations

    def check(self, generation_id: int, best_score: float | None = None) -> TerminationResult:
        if generation_id >= self.max_generations:
            return TerminationResult(
                should_stop=True,
                reason=f"max_generations reached ({generation_id} >= {self.max_generations})",
            )
        return TerminationResult(should_stop=False)


class NoImprovementTerminator:
    """Stop when best score has not improved for N rounds."""

    def __init__(self, no_improvement_rounds: int, min_improvement: float = 0.0):
        self.no_improvement_rounds = no_improvement_rounds
        self.min_improvement = min_improvement
        self._best_score: float | None = None
        self._rounds_without_improvement = 0

    def check(self, generation_id: int, best_score: float | None = None) -> TerminationResult:
        if best_score is None:
            return TerminationResult(should_stop=False)

        if self._best_score is None:
            self._best_score = best_score
            self._rounds_without_improvement = 0
            return TerminationResult(should_stop=False)

        improvement = best_score - self._best_score
        if improvement > self.min_improvement:
            self._best_score = best_score
            self._rounds_without_improvement = 0
            return TerminationResult(should_stop=False)

        self._rounds_without_improvement += 1
        if self._rounds_without_improvement >= self.no_improvement_rounds:
            return TerminationResult(
                should_stop=True,
                reason=f"no improvement for {self.no_improvement_rounds} rounds",
                diagnostics={
                    "best_score": self._best_score,
                    "current_score": best_score,
                    "rounds_without_improvement": self._rounds_without_improvement,
                },
            )

        return TerminationResult(should_stop=False)


class CompositeTerminator:
    """Combine multiple terminators."""

    def __init__(self, terminators: list):
        self.terminators = terminators

    def check(self, generation_id: int, best_score: float | None = None) -> TerminationResult:
        for t in self.terminators:
            result = t.check(generation_id, best_score)
            if result.should_stop:
                return result
        return TerminationResult(should_stop=False)
