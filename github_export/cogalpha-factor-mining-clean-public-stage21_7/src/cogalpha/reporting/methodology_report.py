"""Full methodology report for paper documentation."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class MethodologyReport:
    """Comprehensive methodology report covering all stages."""

    title: str = "Methodology Report"
    data_pipeline: list[str] = field(default_factory=list)
    factor_generation: list[str] = field(default_factory=list)
    quality_control: list[str] = field(default_factory=list)
    evaluation_protocol: list[str] = field(default_factory=list)
    holdout_protocol: list[str] = field(default_factory=list)
    reporting_protocol: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    notes: str = ""

    def __post_init__(self):
        if not self.data_pipeline:
            self.data_pipeline = [
                "Load OHLCV panel data (synthetic or real via AKShare).",
                "Compute forward returns with configurable horizon.",
                "Validate schema with PanelSchemaValidator.",
                "Winsorize at configurable percentiles.",
                "Apply neutralization if enabled.",
            ]
        if not self.factor_generation:
            self.factor_generation = [
                "LLM abstraction layer generates candidate factor expressions.",
                "Multiple agents with distinct generation modes (mild, moderate, creative, divergent, concrete).",
                "Temperature range per mode controls exploration-exploitation trade-off.",
                "Population initialized with fixed size; evolved via mutation and crossover.",
            ]
        if not self.quality_control:
            self.quality_control = [
                "Syntax validation via sandboxed execution.",
                "Leakage detection via static code analysis.",
                "Quality checker evaluates factor coverage, missing rate, and monotonicity.",
                "Invalid or leaked factors are rejected before evaluation.",
            ]
        if not self.evaluation_protocol:
            self.evaluation_protocol = [
                "Train-evaluator computes cross-sectional metrics on in-sample data.",
                "Metrics include IC, Rank IC, ICIR, Rank ICIR, long-short return, turnover.",
                "Elite pool is updated based on train metrics only.",
                "No holdout data is used during training or evolution.",
            ]
        if not self.holdout_protocol:
            self.holdout_protocol = [
                "Frozen factor library is sealed before holdout audit.",
                "HoldoutContract enforces train/holdout separation and no_feedback=True.",
                "HoldoutEvaluator computes diagnostic metrics with 'holdout_' prefix.",
                "ContaminationGuard verifies library hash and absence of feedback.",
            ]
        if not self.reporting_protocol:
            self.reporting_protocol = [
                "All reports are generated from existing artifacts only.",
                "Reports do not modify evolution, evaluation, or holdout logic.",
                "Holdout metrics are documented as diagnostic only.",
                "Mandatory disclaimers are included in every report section.",
            ]
        if not self.limitations:
            self.limitations = [
                "Synthetic data does not capture real market microstructure.",
                "Transaction costs, slippage, and market impact are not modeled.",
                "Single holdout period may not generalize across regimes.",
                "LLM-generated factors may lack economic interpretability.",
                "No statistical tests for multiple comparison or selection bias.",
            ]

    def to_markdown(self) -> str:
        lines = [
            f"# {self.title}",
            "",
            "## Data Pipeline",
        ]
        for step in self.data_pipeline:
            lines.append(f"- {step}")
        lines.append("")
        lines.append("## Factor Generation")
        for step in self.factor_generation:
            lines.append(f"- {step}")
        lines.append("")
        lines.append("## Quality Control")
        for step in self.quality_control:
            lines.append(f"- {step}")
        lines.append("")
        lines.append("## Evaluation Protocol")
        for step in self.evaluation_protocol:
            lines.append(f"- {step}")
        lines.append("")
        lines.append("## Holdout Protocol")
        for step in self.holdout_protocol:
            lines.append(f"- {step}")
        lines.append("")
        lines.append("## Reporting Protocol")
        for step in self.reporting_protocol:
            lines.append(f"- {step}")
        lines.append("")
        lines.append("## Limitations")
        for lim in self.limitations:
            lines.append(f"- {lim}")
        lines.append("")
        if self.notes:
            lines.append(f"## Notes\n{self.notes}\n")
        lines.append("> **Disclaimer**: This methodology report documents the process as implemented. "
                     "It does not validate the process, guarantee results, or imply outperformance. "
                     "This is not investment advice.\n")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "data_pipeline": self.data_pipeline,
            "factor_generation": self.factor_generation,
            "quality_control": self.quality_control,
            "evaluation_protocol": self.evaluation_protocol,
            "holdout_protocol": self.holdout_protocol,
            "reporting_protocol": self.reporting_protocol,
            "limitations": self.limitations,
            "notes": self.notes,
        }
