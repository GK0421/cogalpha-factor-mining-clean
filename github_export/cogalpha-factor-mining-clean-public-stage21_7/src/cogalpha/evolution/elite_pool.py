"""Elite pool for cross-generation factor retention.

Elite selection is based on train metrics only.
Test-period metrics are never used for elite selection.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Optional

from cogalpha.factors.object import FactorObject
from cogalpha.factors.ranking import FactorRanker
from cogalpha.factors.similarity import FactorSimilarityChecker


@dataclass
class ElitePoolConfig:
    """Configuration for elite pool management."""

    top_k: int = 5
    dedup_by_code_hash: bool = True
    dedup_by_similarity_group: bool = True
    similarity_checker: Optional[FactorSimilarityChecker] = None


class ElitePool:
    """Manage elite factors across generations.

    Rules:
    - Keep top_k factors by train rank_score.
    - Deduplicate by code_hash and similarity_group.
    - Reject leakage/suspected factors.
    - Never use test metrics for selection.
    """

    def __init__(self, top_k: int = 5, similarity_checker: Optional[FactorSimilarityChecker] = None):
        self.top_k = top_k
        self._elites: list[FactorObject] = []
        self._similarity_checker = similarity_checker or FactorSimilarityChecker()
        self._ranker = FactorRanker()

    @classmethod
    def from_config(cls, config: ElitePoolConfig) -> "ElitePool":
        """Create from ElitePoolConfig."""
        return cls(top_k=config.top_k, similarity_checker=config.similarity_checker)

    def update(self, candidates: list[FactorObject]) -> None:
        """Update elite pool with new candidates.

        Steps:
        1. Filter out invalid/leakage factors.
        2. Merge with existing elites.
        3. Rank by train score.
        4. Deduplicate by code_hash and similarity_group.
        5. Keep top_k.
        """
        # 1. Filter valid candidates
        valid = [f for f in candidates if f.is_valid() and f.leakage_status not in ("failed", "suspected")]

        # 2. Merge with existing elites
        merged = list(self._elites) + valid
        if not merged:
            self._elites = []
            return

        # 3. Rank by train score
        ranked = self._ranker.rank(merged)

        # 4. Deduplicate
        seen_hashes = set()
        seen_groups = set()
        deduped = []
        for f in ranked:
            if f.code_hash and f.code_hash in seen_hashes:
                continue
            if f.similarity_group >= 0 and f.similarity_group in seen_groups:
                continue
            if f.code_hash:
                seen_hashes.add(f.code_hash)
            if f.similarity_group >= 0:
                seen_groups.add(f.similarity_group)
            deduped.append(f)

        # 5. Keep top_k
        self._elites = deduped[: self.top_k]

    def get_elites(self) -> list[FactorObject]:
        """Return current elite pool."""
        return list(self._elites)

    def save_json(self, path: str) -> None:
        """Save elite pool to JSON."""
        os.makedirs(os.path.dirname(path), exist_ok=True) if os.path.dirname(path) else None
        data = [f.to_dict() for f in self._elites]
        # Redact any api_key fields
        def _redact(obj):
            if isinstance(obj, dict):
                return {k: "***REDACTED***" if "api_key" in k.lower() else _redact(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [_redact(item) for item in obj]
            return obj
        data = _redact(data)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    @classmethod
    def load_json(cls, path: str) -> "ElitePool":
        """Load elite pool from JSON."""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        pool = cls()
        for item in data:
            pool._elites.append(FactorObject.from_dict(item))
        return pool

    def to_markdown(self) -> str:
        """Generate markdown report of elite pool."""
        lines = [
            "# Elite Pool Report",
            "",
            f"**Elite pool size**: {len(self._elites)}",
            f"**Top k limit**: {self.top_k}",
            "",
            "> **Note**: Elite selection is based on train metrics only. "
            "Test-period metrics are not used for selection.",
            "",
            "| Rank | Factor ID | Generation | Operation | Train Score | IC | Rank IC |",
            "|------|-----------|------------|-----------|-------------|----|---------|",
        ]
        for i, f in enumerate(self._elites, start=1):
            ic = f.train_metrics.get("ic", "n/a")
            rankic = f.train_metrics.get("rankic", "n/a")
            lines.append(
                f"| {i} | {f.factor_id} | {f.generation} | {f.operation_type} | {f.rank_score} | {ic} | {rankic} |"
            )
        lines.append("")
        lines.append("## Selection Rules")
        lines.append("- Only valid factors with no leakage.")
        lines.append("- Deduplicated by code_hash and similarity_group.")
        lines.append("- Ranked by train-period composite score.")
        lines.append("- Test metrics are excluded from selection.")
        return "\n".join(lines)
