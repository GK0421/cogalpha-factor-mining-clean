"""FactorGenome — factor's mutable representation layer.

Does not evaluate factors or read data; only expresses factor structure.
Never reads test_metrics.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Any, Optional

from cogalpha.factors.object import FactorObject


@dataclass
class FactorGenome:
    """Represents a factor as an evolvable genome."""

    factor_id: str
    expression: str
    variables: Optional[list[str]] = None
    operators: Optional[list[str]] = None
    constants: Optional[list[float]] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_factor(cls, candidate: FactorObject) -> "FactorGenome":
        """Create a genome from a FactorObject.

        Ignores test_metrics. Uses raw_code or metadata.expression.
        """
        # Prefer expression from metadata if available, else use raw_code
        metadata = getattr(candidate, "metadata", {})
        expr = metadata.get("expression", candidate.raw_code or "")
        return cls(
            factor_id=candidate.factor_id,
            expression=expr,
            metadata={
                "parent_ids": list(candidate.parent_ids),
                "generation": candidate.generation,
                "operation_type": candidate.operation_type,
                # Never include test_metrics
            },
        )

    def to_candidate(self) -> dict:
        """Convert back to a candidate dict (not a full FactorObject)."""
        return {
            "factor_id": self.factor_id,
            "expression": self.expression,
            "metadata": self.metadata,
        }

    def normalized_expression(self) -> str:
        """Return a normalized expression string.

        - Strips outer whitespace
        - Collapses all whitespace
        - Lowercase
        """
        expr = self.expression.strip()
        expr = re.sub(r"\s+", "", expr)  # Remove ALL whitespace
        expr = expr.lower()
        return expr

    def fingerprint(self) -> str:
        """Return a stable hash fingerprint for deduplication.

        - Normalizes whitespace and case
        - Never uses test_metrics
        """
        normalized = self.normalized_expression()
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]

    def __hash__(self) -> int:
        return hash(self.fingerprint())

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FactorGenome):
            return NotImplemented
        return self.fingerprint() == other.fingerprint()
