"""Train evaluation report generator.

Generates a markdown report with train-only metrics and disclaimers.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from cogalpha.evaluation.evaluation_result import EvaluationResult
from cogalpha.data.panel_schema import SchemaValidationReport


@dataclass
class TrainEvaluationReport:
    """Train evaluation report."""

    run_id: str
    git_commit: str = ""
    data_source: str = ""
    train_start: str = ""
    train_end: str = ""
    factor_count: int = 0
    valid_factor_count: int = 0
    invalid_factor_count: int = 0
    schema_report: dict[str, Any] = field(default_factory=dict)
    forward_horizon: int = 5
    min_cross_section_size: int = 30
    metric_definitions: dict[str, str] = field(default_factory=dict)
    top_factors: list[dict[str, Any]] = field(default_factory=list)
    factor_errors: list[dict[str, Any]] = field(default_factory=list)
    missing_coverage_summary: dict[str, Any] = field(default_factory=dict)
    turnover_summary: dict[str, Any] = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)

    def to_markdown(self) -> str:
        lines = [
            "# Train Evaluation Report",
            "",
            f"**Run ID**: {self.run_id}",
            f"**Git Commit**: {self.git_commit}",
            f"**Data Source**: {self.data_source}",
            f"**Train Period**: {self.train_start} to {self.train_end}",
            "",
            "## Factor Summary",
            f"- Total factors: {self.factor_count}",
            f"- Valid factors: {self.valid_factor_count}",
            f"- Invalid factors: {self.invalid_factor_count}",
            "",
            "## Schema Validation",
            f"- Valid: {self.schema_report.get('is_valid', 'N/A')}",
            f"- Duplicate rows: {self.schema_report.get('duplicate_rows', 0)}",
            f"- Negative close: {self.schema_report.get('negative_close_count', 0)}",
            f"- Negative volume: {self.schema_report.get('negative_volume_count', 0)}",
            "",
            "## Evaluation Settings",
            f"- Forward horizon: {self.forward_horizon} days",
            f"- Min cross-section size: {self.min_cross_section_size}",
            "",
            "## Top Factors by Train Score",
            "",
            "| Rank | Factor ID | Mean IC | ICIR | Long-Short | Coverage |",
            "|------|-----------|---------|------|------------|----------|",
        ]
        for i, f in enumerate(self.top_factors[:10], start=1):
            lines.append(
                f"| {i} | {f.get('factor_id', 'N/A')} | {f.get('train_mean_ic', 'N/A')} | {f.get('train_icir', 'N/A')} | {f.get('train_long_short_mean', 'N/A')} | {f.get('train_coverage', 'N/A')} |"
            )
        lines.append("")

        if self.factor_errors:
            lines.append("## Factor Errors")
            for e in self.factor_errors[:10]:
                lines.append(f"- **{e.get('factor_id', 'N/A')}**: {e.get('error', 'N/A')}")
            lines.append("")

        lines.extend([
            "## Missing / Coverage Summary",
            f"- Coverage: {self.missing_coverage_summary.get('coverage', 'N/A')}",
            f"- Missing rate: {self.missing_coverage_summary.get('missing_rate', 'N/A')}",
            "",
            "## Turnover Estimate Summary",
            f"- Mean turnover: {self.turnover_summary.get('mean_turnover', 'N/A')}",
            "",
            "## Limitations",
        ])
        for lim in self.limitations:
            lines.append(f"- {lim}")
        lines.append("")
        lines.extend([
            "## Disclaimer",
            "",
            "> **Train metrics are in-sample diagnostics only.**",
            "> **No holdout or OOS result is used in this report.**",
            "> **This report is not investment advice.**",
            "> **Future returns are used only as training labels within the specified train period.**",
            "> **Independent holdout audit must be performed separately.**",
            "",
        ])
        return "\n".join(lines)

    def save(self, path: Path | str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.to_markdown())
