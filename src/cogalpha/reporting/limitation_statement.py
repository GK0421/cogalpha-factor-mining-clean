"""Research limitation statement for paper reporting."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class LimitationStatement:
    """Mandatory limitation statement for research transparency.

    Explicitly states what the study does NOT claim.
    """

    title: str = "Limitation Statement"
    statements: list[str] = field(default_factory=list)
    forbidden_claims: list[str] = field(default_factory=list)
    allowed_claims: list[str] = field(default_factory=list)
    notes: str = ""

    def __post_init__(self):
        if not self.statements:
            self.statements = [
                "This study documents a methodology for factor mining using LLMs and evolutionary algorithms.",
                "Results are reported as descriptive statistics, not as proof of predictive ability.",
                "In-sample metrics may be optimistic due to selection bias during evolution.",
                "Holdout metrics are diagnostic only and do not validate out-of-sample performance.",
                "Synthetic data lacks the complexity, microstructure, and regime changes of real markets.",
                "Transaction costs, market impact, and liquidity constraints are not modeled.",
                "Multiple testing and data snooping corrections were not applied.",
                "The study does not claim to produce 'stable alpha' or risk-adjusted excess returns.",
                "No buy, sell, or hold recommendations are made.",
                "Independent replication is required before any research claim can be considered robust.",
            ]
        if not self.forbidden_claims:
            self.forbidden_claims = [
                "stable alpha",
                "guaranteed return",
                "risk-free strategy",
                "buy recommendation",
                "sell recommendation",
                "investment advice",
                "outperformance guarantee",
                "market timing ability",
            ]
        if not self.allowed_claims:
            self.allowed_claims = [
                "We describe a reproducible pipeline for factor generation and evaluation.",
                "We report metrics under a defined train/holdout split with no feedback.",
                "We disclose all data sources, preprocessing steps, and limitations.",
                "We encourage independent replication and scrutiny.",
            ]

    def to_markdown(self) -> str:
        lines = [
            f"# {self.title}",
            "",
            "## Statements",
        ]
        for stmt in self.statements:
            lines.append(f"- {stmt}")
        lines.append("")
        lines.append("## Forbidden Claims")
        for claim in self.forbidden_claims:
            lines.append(f"- {claim}")
        lines.append("")
        lines.append("## Allowed Claims")
        for claim in self.allowed_claims:
            lines.append(f"- {claim}")
        lines.append("")
        if self.notes:
            lines.append(f"## Notes\n{self.notes}\n")
        lines.append("> **Disclaimer**: This limitation statement is part of the reproducibility package. "
                     "It does not constitute a legal or financial advisory disclaimer. "
                     "Consult qualified professionals before making investment decisions. "
                     "This is not investment advice.\n")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "statements": self.statements,
            "forbidden_claims": self.forbidden_claims,
            "allowed_claims": self.allowed_claims,
            "notes": self.notes,
        }
