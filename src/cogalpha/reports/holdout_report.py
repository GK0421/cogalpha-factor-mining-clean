"""Holdout report generator.

Generates a markdown report with holdout diagnostics and no-feedback disclaimers.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from cogalpha.holdout.holdout_contract import HoldoutContract
from cogalpha.holdout.holdout_evaluator import HoldoutEvaluatorConfig
from cogalpha.holdout.contamination_guard import ContaminationGuardResult


@dataclass
class HoldoutReport:
    """Holdout audit report generator."""

    audit_run_id: str
    contract: HoldoutContract
    library_manifest: dict
    results: list
    guard_result: ContaminationGuardResult
    config: HoldoutEvaluatorConfig
    git_commit: str = ""
    data_source: str = "synthetic"
    limitations: list[str] = field(default_factory=list)

    def to_markdown(self) -> str:
        lines = [
            "# Holdout Audit Report",
            "",
            f"**Audit Run ID**: {self.audit_run_id}",
            f"**Git Commit**: {self.git_commit}",
            f"**Factor Library Hash**: {self.library_manifest.get('library_hash', 'N/A')}",
            f"**Data Source**: {self.data_source}",
            "",
            "## Periods",
            f"- **Train**: {self.contract.train_start} to {self.contract.train_end}",
            f"- **Holdout**: {self.contract.holdout_start} to {self.contract.holdout_end}",
            "",
            "## Factor Summary",
            f"- Total factors: {self.library_manifest.get('factor_count', len(self.results))}",
            f"- Valid factors: {sum(1 for r in self.results if r.is_valid())}",
            f"- Invalid factors: {sum(1 for r in self.results if not r.is_valid())}",
            "",
            "## Evaluation Settings",
            f"- Forward horizon: {self.config.forward_horizon} days",
            f"- Min cross-section size: {self.config.min_cross_section_size}",
            f"- Quantile count: {self.config.quantile_count}",
            f"- Winsorization: {self.config.winsorize_enabled}",
            f"- Neutralization: {self.config.neutralization_enabled}",
            "",
            "## Holdout Diagnostic Table",
            "",
            "| Factor | Mean IC | ICIR | Long-Short | Coverage | Turnover |",
            "|--------|---------|------|------------|----------|----------|",
        ]
        for r in self.results:
            if r.is_valid():
                m = r.holdout_metrics
                lines.append(
                    f"| {r.factor_id} | {m.get('holdout_mean_ic', 'N/A')} | {m.get('holdout_icir', 'N/A')} | {m.get('holdout_long_short_mean', 'N/A')} | {m.get('holdout_coverage', 'N/A')} | {m.get('holdout_mean_turnover', 'N/A')} |"
                )
        lines.append("")

        # Factor errors
        errors = [r for r in self.results if r.error]
        if errors:
            lines.append("## Factor Errors")
            for r in errors[:10]:
                lines.append(f"- **{r.factor_id}**: {r.error}")
            lines.append("")

        # Coverage / missing summary
        valid_metrics = [r.holdout_metrics for r in self.results if r.is_valid() and r.holdout_metrics]
        if valid_metrics:
            avg_coverage = sum(m.get('holdout_coverage', 0) for m in valid_metrics) / len(valid_metrics)
            avg_missing = sum(m.get('holdout_missing_rate', 0) for m in valid_metrics) / len(valid_metrics)
            lines.extend([
                "## Coverage / Missing Summary",
                f"- Average coverage: {round(avg_coverage, 6)}",
                f"- Average missing rate: {round(avg_missing, 6)}",
                "",
            ])

        # Turnover summary
        turnovers = [m.get('holdout_mean_turnover') for m in valid_metrics if m.get('holdout_mean_turnover') is not None]
        if turnovers:
            avg_turnover = sum(turnovers) / len(turnovers)
            lines.extend([
                "## Turnover Estimate Summary",
                f"- Average turnover: {round(avg_turnover, 6)}",
                "",
            ])

        # Contamination guard result
        lines.extend([
            "## Contamination Guard Result",
            f"- **Passed**: {self.guard_result.passed}",
            f"- **No Feedback Confirmed**: {self.guard_result.no_feedback_confirmed}",
            f"- **Library Hash Before**: {self.guard_result.library_hash_before}",
            f"- **Library Hash After**: {self.guard_result.library_hash_after}",
            "",
        ])
        if self.guard_result.violations:
            lines.append("### Violations")
            for v in self.guard_result.violations:
                lines.append(f"- {v}")
            lines.append("")
        else:
            lines.append("No contamination violations detected.")
            lines.append("")

        # Limitations
        lines.append("## Limitations")
        for lim in self.limitations or ["Synthetic data used for demo", "Holdout metrics are diagnostic only"]:
            lines.append(f"- {lim}")
        lines.append("")

        # Disclaimer (mandatory)
        lines.extend([
            "## Disclaimer",
            "",
            "> **Holdout audit is diagnostic only.**",
            "> **Holdout results must not be used to tune, select, mutate, rank, or discard factors.**",
            "> **No feedback from holdout audit is allowed into the evolution loop.**",
            "> **This report is not investment advice.**",
            "> **Independent replication is required before any research claim.**",
            "",
        ])
        return "\n".join(lines)

    def save(self, path: Path | str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.to_markdown())
