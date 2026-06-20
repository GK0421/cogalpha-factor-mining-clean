"""Panel data schema validation for A-share OHLCV data.

Ensures incoming market data follows the required schema before
evaluation or factor execution.  Does not mutate original data.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd


REQUIRED_COLUMNS = {"date", "symbol", "open", "high", "low", "close", "volume"}
OPTIONAL_COLUMNS = {
    "amount", "pct_change", "is_st", "is_limit_up", "is_limit_down",
    "listed_days", "is_suspended", "industry", "market_cap",
}
ALLOWED_COLUMNS = REQUIRED_COLUMNS | OPTIONAL_COLUMNS


@dataclass
class SchemaValidationReport:
    """Report from schema validation."""
    is_valid: bool
    missing_required: list[str] = field(default_factory=list)
    unexpected_columns: list[str] = field(default_factory=list)
    duplicate_rows: int = 0
    negative_close_count: int = 0
    negative_volume_count: int = 0
    date_parse_errors: int = 0
    symbol_parse_errors: int = 0
    numeric_parse_errors: int = 0
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "missing_required": self.missing_required,
            "unexpected_columns": self.unexpected_columns,
            "duplicate_rows": self.duplicate_rows,
            "negative_close_count": self.negative_close_count,
            "negative_volume_count": self.negative_volume_count,
            "date_parse_errors": self.date_parse_errors,
            "symbol_parse_errors": self.symbol_parse_errors,
            "numeric_parse_errors": self.numeric_parse_errors,
            "warnings": self.warnings,
            "errors": self.errors,
        }


class PanelSchemaValidator:
    """Validate panel data schema without mutating the input."""

    def validate(self, df: pd.DataFrame) -> SchemaValidationReport:
        report = SchemaValidationReport(is_valid=True)

        # 1. Required columns
        cols = set(df.columns)
        missing = REQUIRED_COLUMNS - cols
        if missing:
            report.is_valid = False
            report.missing_required = sorted(missing)
            report.errors.append(f"Missing required columns: {missing}")

        # 2. Unexpected columns
        unexpected = cols - ALLOWED_COLUMNS
        if unexpected:
            report.unexpected_columns = sorted(unexpected)
            report.warnings.append(f"Unexpected columns (ignored): {unexpected}")

        # 3. Duplicate date-symbol
        if "date" in df.columns and "symbol" in df.columns:
            dupes = df.duplicated(subset=["date", "symbol"]).sum()
            if dupes > 0:
                report.duplicate_rows = int(dupes)
                report.errors.append(f"Duplicate date-symbol rows: {dupes}")
                report.is_valid = False

        # 4. Check date type
        if "date" in df.columns:
            try:
                pd.to_datetime(df["date"], errors="raise")
            except Exception as e:
                report.date_parse_errors += 1
                report.errors.append(f"Date parse error: {e}")
                report.is_valid = False

        # 5. Check symbol type
        if "symbol" in df.columns:
            try:
                df["symbol"].astype(str)
            except Exception as e:
                report.symbol_parse_errors += 1
                report.errors.append(f"Symbol parse error: {e}")
                report.is_valid = False

        # 6. Check OHLCV numeric and non-negative
        for col in ("open", "high", "low", "close", "volume"):
            if col not in df.columns:
                continue
            try:
                s = pd.to_numeric(df[col], errors="coerce")
                if s.isna().any():
                    report.numeric_parse_errors += int(s.isna().sum())
                    report.errors.append(f"Non-numeric values in {col}")
                    report.is_valid = False
                if col == "close":
                    neg = (s <= 0).sum()
                    if neg > 0:
                        report.negative_close_count = int(neg)
                        report.errors.append(f"Non-positive close prices: {neg}")
                        report.is_valid = False
                if col == "volume":
                    neg = (s < 0).sum()
                    if neg > 0:
                        report.negative_volume_count = int(neg)
                        report.errors.append(f"Negative volumes: {neg}")
                        report.is_valid = False
            except Exception as e:
                report.errors.append(f"Error checking {col}: {e}")
                report.is_valid = False

        return report

    def validate_silent(self, df: pd.DataFrame) -> bool:
        """Quick validation returning only bool."""
        return self.validate(df).is_valid
