"""Per-factor documentation card for paper reporting."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from cogalpha.factors.object import FactorObject


@dataclass
class FactorCard:
    """Documentation card for a single factor.

    Uses FactorObject.to_dict() and adds holdout metrics as diagnostic only.
    """
    factor: FactorObject
    holdout_metrics: dict = field(default_factory=dict)
    card_id: str = ""
    notes: str = ""

    def __post_init__(self):
        if not self.card_id:
            self.card_id = f"card_{self.factor.factor_id}"

    def to_markdown(self) -> str:
        d = self.factor.to_dict()
        lines = [
            f"## Factor Card: {self.factor.factor_id}",
            "",
            f"- **Factor ID**: {self.factor.factor_id}",
            f"- **Agent ID**: {self.factor.agent_id}",
            f"- **Mode**: {self.factor.mode}",
            f"- **Generation**: {self.factor.generation}",
            f"- **Operation Type**: {self.factor.operation_type}",
            f"- **Quality Status**: {self.factor.quality_status}",
            f"- **Leakage Status**: {self.factor.leakage_status}",
            f"- **Status**: {self.factor.status}",
            "",
            "### Code Hash",
            f"`{self.factor.code_hash}`",
            "",
            "### Raw Code",
            "```python",
            self.factor.raw_code,
            "```",
            "",
            "### Train Metrics (In-Sample)",
        ]
        train = self.factor.train_metrics or {}
        if train:
            for k, v in train.items():
                lines.append(f"- **{k}**: {v}")
        else:
            lines.append("- No train metrics available.")
        lines.append("")

        lines.append("### Holdout Metrics (Diagnostic Only)")
        if self.holdout_metrics:
            for k, v in self.holdout_metrics.items():
                lines.append(f"- **{k}**: {v}")
        else:
            lines.append("- No holdout metrics available.")
        lines.append("")

        lines.append("### Parent IDs")
        if self.factor.parent_ids:
            lines.append(", ".join(self.factor.parent_ids))
        else:
            lines.append("- None (initial generation)")
        lines.append("")

        if self.notes:
            lines.append(f"### Notes\n{self.notes}\n")

        lines.append("> **Disclaimer**: Holdout metrics are diagnostic only. "
                     "They must not be used to select, rank, mutate, or discard factors. "
                     "This card does not constitute investment advice.\n")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "card_id": self.card_id,
            "factor": self.factor.to_dict(),
            "holdout_metrics": self.holdout_metrics,
            "notes": self.notes,
        }
