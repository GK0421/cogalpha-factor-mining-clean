"""HoldoutAudit: orchestrate independent holdout evaluation with no feedback.

Loads contract, frozen library, runs evaluator, runs contamination guard,
exports artifacts, generates report.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from cogalpha.holdout.holdout_contract import HoldoutContract
from cogalpha.holdout.frozen_factor_library import FrozenFactorLibrary
from cogalpha.holdout.holdout_evaluator import HoldoutEvaluator, HoldoutEvaluatorConfig
from cogalpha.holdout.contamination_guard import ContaminationGuard
from cogalpha.reports.holdout_report import HoldoutReport


class HoldoutAudit:
    """End-to-end holdout audit orchestrator."""

    def __init__(
        self,
        panel_data: pd.DataFrame,
        contract: HoldoutContract,
        config: HoldoutEvaluatorConfig | None = None,
        output_root: str = "outputs/holdout_audit",
    ):
        self.panel_data = panel_data
        self.contract = contract
        self.config = config or HoldoutEvaluatorConfig()
        self.output_root = Path(output_root)
        self.audit_run_id = contract.audit_run_id
        self.output_dir = self.output_root / self.audit_run_id

    def run(
        self,
        library: FrozenFactorLibrary,
    ) -> dict[str, Any]:
        """Run full holdout audit and export artifacts."""
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Record hash before
        hash_before = library.library_hash

        # 1. Export contract
        self._export_contract()

        # 2. Export library manifest
        self._export_library_manifest(library)

        # 3. Evaluate
        evaluator = HoldoutEvaluator(
            self.panel_data,
            self.contract,
            self.config,
        )
        results = evaluator.evaluate_batch(library)

        # 4. Export metrics CSV
        self._export_metrics_csv(results)

        # 5. Export errors
        self._export_errors(results)

        # 6. Export method config
        self._export_method_config()

        # 7. Export audit trail
        self._export_audit_trail(results)

        # 8. Run contamination guard
        hash_after = library.library_hash
        guard = ContaminationGuard(output_root=str(self.output_root))
        guard_result = guard.check(
            library_hash_before=hash_before,
            library_hash_after=hash_after,
            holdout_results=results,
            no_feedback=self.contract.no_feedback,
            output_path=str(self.output_dir),
        )

        # 9. Export contamination guard report
        self._export_guard_report(guard_result)

        # 10. Generate holdout report
        report = HoldoutReport(
            audit_run_id=self.audit_run_id,
            contract=self.contract,
            library_manifest=library.to_dict(),
            results=results,
            guard_result=guard_result,
            config=self.config,
        )
        report_path = self.output_dir / "holdout_report.md"
        report.save(report_path)

        return {
            "audit_run_id": self.audit_run_id,
            "output_dir": str(self.output_dir),
            "factor_count": len(library),
            "valid_count": sum(1 for r in results if r.is_valid()),
            "invalid_count": sum(1 for r in results if not r.is_valid()),
            "contamination_guard_passed": guard_result.passed,
            "contamination_guard_violations": guard_result.violations,
            "library_hash_before": hash_before,
            "library_hash_after": hash_after,
            "report_path": str(report_path),
        }

    def _export_contract(self) -> None:
        path = self.output_dir / "holdout_contract.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.contract.to_dict(), f, indent=2, ensure_ascii=False)

    def _export_library_manifest(self, library: FrozenFactorLibrary) -> None:
        path = self.output_dir / "frozen_factor_library_manifest.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(library.to_dict(), f, indent=2, ensure_ascii=False)

    def _export_metrics_csv(self, results: list) -> None:
        path = self.output_dir / "holdout_metrics.csv"
        rows = []
        for r in results:
            row = {"factor_id": r.factor_id, "status": r.status}
            if r.holdout_metrics:
                row.update(r.holdout_metrics)
            rows.append(row)
        if rows:
            df = pd.DataFrame(rows)
            df.to_csv(path, index=False, encoding="utf-8")

    def _export_errors(self, results: list) -> None:
        path = self.output_dir / "holdout_factor_errors.jsonl"
        with open(path, "w", encoding="utf-8") as f:
            for r in results:
                if r.error:
                    f.write(json.dumps({"factor_id": r.factor_id, "error": r.error}, ensure_ascii=False) + "\n")

    def _export_method_config(self) -> None:
        path = self.output_dir / "method_config.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump({
                "forward_horizon": self.config.forward_horizon,
                "min_cross_section_size": self.config.min_cross_section_size,
                "quantile_count": self.config.quantile_count,
                "winsorize_enabled": self.config.winsorize_enabled,
                "winsorize_lower": self.config.winsorize_lower,
                "winsorize_upper": self.config.winsorize_upper,
                "neutralization_enabled": self.config.neutralization_enabled,
                "no_feedback": self.contract.no_feedback,
            }, f, indent=2, ensure_ascii=False)

    def _export_audit_trail(self, results: list) -> None:
        path = self.output_dir / "holdout_audit_trail.jsonl"
        with open(path, "w", encoding="utf-8") as f:
            for r in results:
                record = {
                    "factor_id": r.factor_id,
                    "status": r.status,
                    "evaluated_at": r.evaluated_at,
                    "holdout_metrics": r.holdout_metrics,
                    "diagnostics": r.diagnostics,
                }
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def _export_guard_report(self, guard_result) -> None:
        path = self.output_dir / "contamination_guard_report.md"
        lines = [
            "# Contamination Guard Report",
            "",
            f"**Timestamp**: {guard_result.timestamp}",
            f"**Library Hash Before**: {guard_result.library_hash_before}",
            f"**Library Hash After**: {guard_result.library_hash_after}",
            f"**No Feedback Confirmed**: {guard_result.no_feedback_confirmed}",
            f"**Passed**: {guard_result.passed}",
            "",
            "## Checked Paths",
        ]
        for p in guard_result.checked_paths:
            lines.append(f"- {p}")
        lines.append("")
        if guard_result.violations:
            lines.append("## Violations")
            for v in guard_result.violations:
                lines.append(f"- **{v}**")
        else:
            lines.append("## Violations")
            lines.append("No violations detected.")
        lines.append("")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
