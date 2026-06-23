"""Offspring validation — lightweight syntax/structure checks.

Does not run backtests. Only checks expression validity and safety.
Never reads test_metrics.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from cogalpha.evolution.factor_genome import FactorGenome


ALLOWED_FUNCTIONS = {"rank", "zscore", "log", "abs", "min", "max", "mean", "std", "sum", "sqrt"}
MAX_EXPRESSION_LENGTH = 2000


@dataclass
class OffspringValidationResult:
    """Result of validating an offspring expression."""

    is_valid: bool
    reason: Optional[str] = None
    warnings: list[str] = field(default_factory=list)
    normalized_expression: Optional[str] = None
    fingerprint: Optional[str] = None


class OffspringValidator:
    """Validate offspring expressions for safety and structure."""

    def __init__(self, max_length: int = MAX_EXPRESSION_LENGTH):
        self.max_length = max_length

    def validate(self, genome: FactorGenome) -> OffspringValidationResult:
        """Validate a genome's expression."""
        expr = genome.expression
        warnings = []

        # 1. Non-empty
        if not expr or not expr.strip():
            return OffspringValidationResult(
                is_valid=False,
                reason="Expression is empty",
                warnings=warnings,
            )

        # 2. Length limit
        if len(expr) > self.max_length:
            return OffspringValidationResult(
                is_valid=False,
                reason=f"Expression exceeds max length {self.max_length}",
                warnings=warnings,
            )

        # 3. Dangerous keywords
        dangerous_patterns = [
            r"\bimport\b",
            r"\bexec\b",
            r"\beval\b",
            r"\bopen\s*\(",
            r"\bos\.",
            r"\bsys\.",
            r"\bsubprocess\b",
            r"\b__\w+__\b",
        ]
        for pattern in dangerous_patterns:
            if re.search(pattern, expr, re.IGNORECASE):
                return OffspringValidationResult(
                    is_valid=False,
                    reason=f"Expression contains dangerous pattern: {pattern}",
                    warnings=warnings,
                )

        # 4. API key patterns
        if re.search(r"\bsk-[a-zA-Z0-9]{10,}", expr):
            return OffspringValidationResult(
                is_valid=False,
                reason="Expression contains potential API key pattern",
                warnings=warnings,
            )
        if "DEEPSEEK_API_KEY" in expr:
            return OffspringValidationResult(
                is_valid=False,
                reason="Expression contains environment variable reference",
                warnings=warnings,
            )

        # 5. test_metrics reference
        if "test_metrics" in expr.lower():
            return OffspringValidationResult(
                is_valid=False,
                reason="Expression references test_metrics",
                warnings=warnings,
            )

        # 6. Parentheses balance
        if not self._balanced_parens(expr):
            return OffspringValidationResult(
                is_valid=False,
                reason="Unbalanced parentheses",
                warnings=warnings,
            )

        # 7. Whitelist check (conservative: allow basic math and known functions)
        # Extract all potential function calls
        func_calls = re.findall(r"([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", expr)
        unknown = [f for f in func_calls if f not in ALLOWED_FUNCTIONS]
        if unknown:
            warnings.append(f"Unknown functions: {unknown}")
            # We don't reject for unknown functions, just warn

        normalized = genome.normalized_expression()
        fingerprint = genome.fingerprint()

        return OffspringValidationResult(
            is_valid=True,
            reason=None,
            warnings=warnings,
            normalized_expression=normalized,
            fingerprint=fingerprint,
        )

    @staticmethod
    def _balanced_parens(expr: str) -> bool:
        """Check if parentheses are balanced."""
        count = 0
        for ch in expr:
            if ch == "(":
                count += 1
            elif ch == ")":
                count -= 1
            if count < 0:
                return False
        return count == 0
