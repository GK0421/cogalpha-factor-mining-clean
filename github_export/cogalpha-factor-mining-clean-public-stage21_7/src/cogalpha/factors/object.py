"""Core FactorObject dataclass for the CogAlpha factor mining framework."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class FactorObject:
    """Represents a single mined factor and its metadata.
    
    Extended for Stage 3 evolution tracking.
    """

    factor_id: str
    agent_id: str
    mode: str
    raw_response: str
    raw_code: str
    status: str = "pending"
    errors: list[str] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    # Stage 3 extended fields
    generation: int = 0
    parent_ids: list[str] = field(default_factory=list)
    operation_type: str = "initial"  # initial | mutation | crossover | repaired
    code_hash: str = ""
    prompt_hash: str = ""
    response_hash: str = ""
    quality_status: str = "pending"  # pending | passed | failed
    leakage_status: str = "pending"  # pending | passed | failed | suspected
    train_metrics: dict = field(default_factory=dict)
    test_metrics: dict = field(default_factory=dict)
    rank_score: float = 0.0
    similarity_group: int = -1

    def __post_init__(self):
        if not self.code_hash and self.raw_code:
            self.code_hash = hashlib.sha256(self.raw_code.encode("utf-8")).hexdigest()[:16]
        if not self.response_hash and self.raw_response:
            self.response_hash = hashlib.sha256(self.raw_response.encode("utf-8")).hexdigest()[:16]
        # Back-compat: if metrics set but train_metrics empty, sync them
        if self.metrics and not self.train_metrics:
            self.train_metrics = dict(self.metrics)

    def composite_score(self) -> float:
        """Compute a composite score from metrics (legacy)."""
        if not self.metrics:
            return 0.0
        ic = self.metrics.get("ic", 0.0)
        rankic = self.metrics.get("rankic", 0.0)
        icir = self.metrics.get("icir", 0.0)
        rankicir = self.metrics.get("rankicir", 0.0)
        return abs(ic) * 0.2 + abs(rankic) * 0.2 + abs(icir) * 0.3 + abs(rankicir) * 0.3

    def train_ic(self) -> float:
        """Return mean IC from train metrics."""
        return self.train_metrics.get("ic", 0.0)

    def train_rank_ic(self) -> float:
        """Return rank IC from train metrics."""
        return self.train_metrics.get("rankic", 0.0)

    def is_valid(self) -> bool:
        """Return True if factor passed quality and leakage checks."""
        return self.status not in ("invalid", "rejected") and \
               self.quality_status != "failed" and \
               self.leakage_status not in ("failed", "suspected")

    def is_elite(self) -> bool:
        """Return True if factor is marked as elite."""
        return self.status == "elite"

    def to_dict(self) -> dict:
        """Return a serializable dictionary representation."""
        return {
            "factor_id": self.factor_id,
            "agent_id": self.agent_id,
            "mode": self.mode,
            "raw_response": self.raw_response,
            "raw_code": self.raw_code,
            "status": self.status,
            "errors": self.errors,
            "metrics": self.metrics,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else self.created_at,
            # Stage 3
            "generation": self.generation,
            "parent_ids": self.parent_ids,
            "operation_type": self.operation_type,
            "code_hash": self.code_hash,
            "prompt_hash": self.prompt_hash,
            "response_hash": self.response_hash,
            "quality_status": self.quality_status,
            "leakage_status": self.leakage_status,
            "train_metrics": self.train_metrics,
            "test_metrics": self.test_metrics,
            "rank_score": self.rank_score,
            "similarity_group": self.similarity_group,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "FactorObject":
        """Restore from dictionary."""
        # Remove datetime field for manual parsing
        created_at_raw = data.pop("created_at", None)
        obj = cls(**data)
        if created_at_raw and isinstance(created_at_raw, str):
            obj.created_at = datetime.fromisoformat(created_at_raw)
        return obj
