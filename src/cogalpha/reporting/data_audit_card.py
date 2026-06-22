"""Data quality audit card for paper reporting."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class DataAuditCard:
    """Documentation card for data quality and preprocessing audit.

    Describes the data source, cleaning steps, and known quality issues.
    """
    data_source: str = "synthetic"
    train_period: str = ""
    holdout_period: str = ""
    symbols_count: int = 0
    observations_count: int = 0
    missing_rate: float = 0.0
    cleaning_steps: list[str] = field(default_factory=list)
    quality_issues: list[str] = field(default_factory=list)
    schema_valid: bool = True
    schema_errors: list[str] = field(default_factory=list)
    notes: str = ""

    def __post_init__(self):
        if not self.cleaning_steps:
            self.cleaning_steps = [
                "Forward returns computed with horizons=(5,).",
                "Winsorization applied at 1st and 99th percentiles.",
                "Schema validation against PanelSchemaValidator.",
            ]
        if not self.quality_issues:
            self.quality_issues = [
                "Synthetic data does not capture market microstructure.",
                "Survivorship bias not modeled.",
                "Transaction costs and market impact ignored.",
            ]

    def to_markdown(self) -> str:
        lines = [
            "# Data Quality Audit Card",
            "",
            f"- **Data Source**: {self.data_source}",
            f"- **Train Period**: {self.train_period or 'N/A'}",
            f"- **Holdout Period**: {self.holdout_period or 'N/A'}",
            f"- **Symbols Count**: {self.symbols_count}",
            f"- **Observations Count**: {self.observations_count}",
            f"- **Missing Rate**: {self.missing_rate}",
            f"- **Schema Valid**: {self.schema_valid}",
            "",
            "## Cleaning Steps",
        ]
        for step in self.cleaning_steps:
            lines.append(f"- {step}")
        lines.append("")
        lines.append("## Quality Issues")
        for issue in self.quality_issues:
            lines.append(f"- {issue}")
        lines.append("")
        if self.schema_errors:
            lines.append("## Schema Errors")
            for err in self.schema_errors:
                lines.append(f"- {err}")
            lines.append("")
        if self.notes:
            lines.append(f"## Notes\n{self.notes}\n")
        lines.append("> **Disclaimer**: Data quality descriptions are for transparency only. "
                     "They do not validate the economic meaning of factors or guarantee predictive power. "
                     "This is not investment advice.\n")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "data_source": self.data_source,
            "train_period": self.train_period,
            "holdout_period": self.holdout_period,
            "symbols_count": self.symbols_count,
            "observations_count": self.observations_count,
            "missing_rate": self.missing_rate,
            "cleaning_steps": self.cleaning_steps,
            "quality_issues": self.quality_issues,
            "schema_valid": self.schema_valid,
            "schema_errors": self.schema_errors,
            "notes": self.notes,
        }
