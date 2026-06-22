"""HoldoutContract enforces strict train-holdout separation.

The contract defines the boundary between training and holdout evaluation.
It is validated before any holdout audit runs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class HoldoutContract:
    """Immutable contract defining the holdout audit boundary.

    Attributes:
        train_start: Training period start (inclusive).
        train_end: Training period end (inclusive).
        holdout_start: Holdout period start (inclusive). Must be > train_end.
        holdout_end: Holdout period end (inclusive).
        factor_library_hash: Deterministic hash of the frozen factor library.
        audit_run_id: Unique identifier for this audit run.
        no_feedback: If True (default), holdout results must NOT flow back to evolution.
    """

    train_start: str
    train_end: str
    holdout_start: str
    holdout_end: str
    factor_library_hash: str
    audit_run_id: str = field(default_factory=lambda: datetime.now(timezone.utc).strftime("audit_%Y%m%d_%H%M%S"))
    no_feedback: bool = True

    def __post_init__(self):
        # Parse dates and validate ordering
        train_start_dt = self._parse_date(self.train_start)
        train_end_dt = self._parse_date(self.train_end)
        holdout_start_dt = self._parse_date(self.holdout_start)
        holdout_end_dt = self._parse_date(self.holdout_end)

        if train_end_dt >= holdout_start_dt:
            raise ValueError(
                f"train_end ({self.train_end}) must be strictly before holdout_start ({self.holdout_start})."
            )
        if holdout_start_dt > holdout_end_dt:
            raise ValueError(
                f"holdout_start ({self.holdout_start}) must be before or equal to holdout_end ({self.holdout_end})."
            )
        if train_start_dt > train_end_dt:
            raise ValueError(
                f"train_start ({self.train_start}) must be before or equal to train_end ({self.train_end})."
            )

        # Check no overlap
        if not (train_end_dt < holdout_start_dt):
            raise ValueError("Train and holdout periods must not overlap.")

        # Validate hash is non-empty
        if not self.factor_library_hash or not self.factor_library_hash.strip():
            raise ValueError("factor_library_hash must be a non-empty string.")

    @staticmethod
    def _parse_date(date_str: str) -> datetime:
        """Parse date string. Accepts ISO format and YYYY-MM-DD."""
        try:
            return datetime.fromisoformat(date_str)
        except ValueError:
            try:
                return datetime.strptime(date_str, "%Y-%m-%d")
            except ValueError as e:
                raise ValueError(f"Invalid date format: {date_str}. Expected ISO or YYYY-MM-DD.") from e

    def to_dict(self) -> dict[str, Any]:
        return {
            "train_start": self.train_start,
            "train_end": self.train_end,
            "holdout_start": self.holdout_start,
            "holdout_end": self.holdout_end,
            "factor_library_hash": self.factor_library_hash,
            "audit_run_id": self.audit_run_id,
            "no_feedback": self.no_feedback,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "HoldoutContract":
        return cls(
            train_start=data["train_start"],
            train_end=data["train_end"],
            holdout_start=data["holdout_start"],
            holdout_end=data["holdout_end"],
            factor_library_hash=data["factor_library_hash"],
            audit_run_id=data.get("audit_run_id", datetime.now(timezone.utc).strftime("audit_%Y%m%d_%H%M%S")),
            no_feedback=data.get("no_feedback", True),
        )
