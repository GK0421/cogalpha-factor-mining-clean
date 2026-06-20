"""Train evaluator protocol and mock implementation."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Protocol

from cogalpha.evaluation.evaluation_contract import EvaluationContract
from cogalpha.evaluation.evaluation_result import EvaluationResult


class TrainEvaluator(Protocol):
    """Protocol for train-only evaluator."""

    def evaluate_one(
        self,
        candidate: Any,
        train_data: Any = None,
        config: dict[str, Any] | None = None,
    ) -> EvaluationResult:
        ...

    def evaluate_batch(
        self,
        candidates: list[Any],
        train_data: Any = None,
        config: dict[str, Any] | None = None,
    ) -> list[EvaluationResult]:
        ...


@dataclass
class MockTrainEvaluator:
    """Deterministic mock evaluator for testing and demo.

    Uses sha256 of normalized expression + seed to generate stable pseudo-random metrics.
    Never reads test_metrics. Never accesses network.
    """

    seed: int = 42
    contract: EvaluationContract = EvaluationContract()

    def evaluate_one(
        self,
        candidate: Any,
        train_data: Any = None,
        config: dict[str, Any] | None = None,
    ) -> EvaluationResult:
        """Evaluate a single candidate."""
        self.contract.validate_candidate_input(candidate)
        sanitized = self.contract.sanitize_candidate(candidate)

        # Extract expression
        expression = getattr(sanitized, "raw_code", "") or getattr(sanitized, "expression", "") or ""

        # Generate deterministic metrics
        metrics = self._generate_metrics(expression)

        result = EvaluationResult(
            factor_id=getattr(sanitized, "factor_id", "unknown"),
            train_metrics=metrics,
            status="ok",
        )

        # Validate output
        self.contract.validate_metrics_output(result.train_metrics)
        return result

    def evaluate_batch(
        self,
        candidates: list[Any],
        train_data: Any = None,
        config: dict[str, Any] | None = None,
    ) -> list[EvaluationResult]:
        """Evaluate a batch of candidates."""
        results = []
        for candidate in candidates:
            try:
                result = self.evaluate_one(candidate, train_data, config)
            except Exception as e:
                result = EvaluationResult(
                    factor_id=getattr(candidate, "factor_id", "unknown"),
                    train_metrics={},
                    status="error",
                    error=str(e),
                    warnings=["Batch evaluation error"],
                )
            results.append(result)
        return results

    def _generate_metrics(self, expression: str) -> dict[str, float]:
        """Generate deterministic train metrics from expression."""
        # Normalize expression
        normalized = expression.strip().lower()
        normalized = "".join(normalized.split())  # Remove all whitespace

        # Use sha256 for deterministic pseudo-randomness
        hash_input = f"{normalized}|seed={self.seed}"
        hash_digest = hashlib.sha256(hash_input.encode("utf-8")).hexdigest()

        # Extract 6 values from hash
        values = []
        for i in range(6):
            hex_val = hash_digest[i * 8 : (i + 1) * 8]
            int_val = int(hex_val, 16)
            values.append(int_val / (2**32 - 1))  # Normalize to 0-1

        # Map to metrics with some realistic ranges
        train_ic = (values[0] - 0.5) * 0.4  # -0.2 to 0.2
        train_rank_ic = (values[1] - 0.5) * 0.5  # -0.25 to 0.25
        train_ir = values[2] * 2.0  # 0 to 2
        train_turnover = values[3] * 0.5  # 0 to 0.5
        train_coverage = 0.5 + values[4] * 0.5  # 0.5 to 1.0
        train_missing_rate = values[5] * 0.2  # 0 to 0.2

        return {
            "train_ic": round(train_ic, 6),
            "train_rank_ic": round(train_rank_ic, 6),
            "train_ir": round(train_ir, 6),
            "train_turnover": round(train_turnover, 6),
            "train_coverage": round(train_coverage, 6),
            "train_missing_rate": round(train_missing_rate, 6),
        }
