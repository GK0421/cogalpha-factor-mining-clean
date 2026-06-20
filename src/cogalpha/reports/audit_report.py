"""Audit report writers for CogAlpha experiments."""

import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cogalpha.factors.object import FactorObject


DISCLAIMER = "本结果仅为工程验证和研究探索，不构成投资建议。"


class AuditReportWriter:
    """Write structured audit reports for experiment runs."""

    @staticmethod
    def _write_md(path: str | Path, lines: list[str]) -> None:
        """Write markdown lines to a file, prepending the disclaimer."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        full_lines = [f"> **Disclaimer**: {DISCLAIMER}", ""] + lines
        path.write_text("\n".join(full_lines), encoding="utf-8")

    @staticmethod
    def write_manifest(manifest: dict, path: str | Path) -> None:
        """Write experiment manifest as JSON."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Ensure no api_key leaks into the manifest
        clean = AuditReportWriter._redact_keys(manifest)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(clean, f, ensure_ascii=False, indent=2)

    @staticmethod
    def write_factor_audit(factors: list[FactorObject], path: str | Path) -> None:
        """Write a markdown audit report of all factors with classification."""
        lines = []
        lines.append("# Factor Audit Report\n")
        lines.append(f"Generated at: {datetime.now(timezone.utc).isoformat()}\n")

        total = len(factors)
        elites = [f for f in factors if f.status == "elite"]
        valid = [f for f in factors if f.status == "valid"]
        invalid = [f for f in factors if f.status == "invalid"]

        lines.append("## Summary")
        lines.append(f"- Total factors: {total}")
        lines.append(f"- Elite: {len(elites)}")
        lines.append(f"- Valid: {len(valid)}")
        lines.append(f"- Invalid: {len(invalid)}\n")

        lines.append("## Factor Table")
        lines.append(
            "| factor_id | agent_id | status | composite_score | ic | rankic | icir | rankicir | errors |"
        )
        lines.append(
            "|-----------|----------|--------|-----------------|-----|--------|------|----------|--------|"
        )
        for f in factors:
            m = f.metrics or {}
            errors = "; ".join(f.errors) if f.errors else "none"
            lines.append(
                f"| {f.factor_id} | {f.agent_id} | {f.status} | "
                f"{m.get('composite_score', '')} | {m.get('ic', '')} | "
                f"{m.get('rankic', '')} | {m.get('icir', '')} | {m.get('rankicir', '')} | {errors} |"
            )
        lines.append("")

        lines.append("## Classification")
        lines.append("- **Elite**: Top-performing factors with composite_score > 0.15 and passed all checks.")
        lines.append("- **Valid**: Factors that passed all checks but did not meet elite threshold.")
        lines.append("- **Invalid**: Factors that failed syntax, quality, leakage, or evaluation checks.\n")

        AuditReportWriter._write_md(path, lines)

    @staticmethod
    def write_leakage_report(results: list[dict], path: str | Path) -> None:
        """Write a markdown leakage report with per-factor status."""
        lines = []
        lines.append("# Leakage Audit Report\n")
        lines.append(f"Generated at: {datetime.now(timezone.utc).isoformat()}\n")

        lines.append("## Per-Factor Leakage Status")
        lines.append("| factor_id | suspected_leakage | max_diff | failed_dates | error |")
        lines.append("|-----------|-------------------|----------|--------------|-------|")
        for r in results:
            factor_id = r.get("factor_id", "unknown")
            suspected = r.get("suspected_leakage", False)
            max_diff = r.get("max_diff", "")
            failed = ", ".join(r.get("failed_dates", [])) or "none"
            error = r.get("error", "")
            lines.append(f"| {factor_id} | {suspected} | {max_diff} | {failed} | {error} |")
        lines.append("")

        any_leakage = any(r.get("suspected_leakage", False) for r in results)
        lines.append("## Summary")
        if any_leakage:
            lines.append("⚠️ **Leakage detected** in one or more factors. Review failed dates above.")
        else:
            lines.append("✅ No leakage detected in any factor.")
        lines.append("")

        AuditReportWriter._write_md(path, lines)

    @staticmethod
    def write_data_quality_report(report: dict, path: str | Path) -> None:
        """Write a markdown data quality report from a DataValidator anomaly report."""
        lines = []
        lines.append("# Data Quality Report\n")
        lines.append(f"Generated at: {datetime.now(timezone.utc).isoformat()}\n")

        lines.append("## OHLCV Checks")
        ohlcv = report.get("ohlcv", {})
        for key, val in ohlcv.items():
            lines.append(f"- **{key}**: {val}")
        lines.append("")

        lines.append("## Missing Values")
        missing = report.get("missing", {})
        if missing:
            for col, count in missing.items():
                lines.append(f"- {col}: {count}")
        else:
            lines.append("No missing value data available.")
        lines.append("")

        lines.append("## Total Rows")
        lines.append(f"{report.get('total_rows', 'N/A')}")
        lines.append("")

        AuditReportWriter._write_md(path, lines)

    @staticmethod
    def write_prompt_audit(prompts: list[dict], path: str | Path) -> None:
        """Write prompt audit as JSON Lines, one prompt per line, with no api_key."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            for p in prompts:
                clean = AuditReportWriter._redact_keys(p)
                f.write(json.dumps(clean, ensure_ascii=False) + "\n")

    @staticmethod
    def _redact_keys(obj: Any) -> Any:
        """Recursively redact any key containing 'api_key'."""
        if isinstance(obj, dict):
            return {
                k: "***REDACTED***" if "api_key" in k else AuditReportWriter._redact_keys(v)
                for k, v in obj.items()
            }
        elif isinstance(obj, list):
            return [AuditReportWriter._redact_keys(item) for item in obj]
        elif isinstance(obj, str):
            if obj.startswith("sk-") and len(obj) > 10:
                return "sk-REDACTED"
            return obj
        return obj
