"""Audit export utilities for evolution runs."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from cogalpha.evolution.generation_report import GenerationRunResult


class AuditExporter:
    """Export audit trail, generation summary, and best factors."""

    def __init__(self, output_dir: Path | str = "outputs/evolution"):
        self.output_dir = Path(output_dir)

    def export_audit_trail(self, run_result: GenerationRunResult, run_id: str) -> Path:
        """Export audit trail as JSONL."""
        run_dir = self.output_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        path = run_dir / "audit_trail.jsonl"

        with open(path, "w", encoding="utf-8", newline="") as f:
            for entry in run_result.audit_trail:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return path

    def export_generation_summary(self, run_result: GenerationRunResult, run_id: str) -> Path:
        """Export generation summary as CSV."""
        run_dir = self.output_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        path = run_dir / "generation_summary.csv"

        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "generation_id",
                "candidate_count",
                "elite_count",
                "parent_count",
                "offspring_count",
                "best_train_ic",
                "seed",
            ])
            for gen in run_result.generations:
                state = gen.generation_state
                best_ic = max(
                    (c.train_metrics.get("train_ic", 0.0) for c in gen.ranked_candidates),
                    default=0.0,
                )
                writer.writerow([
                    state.generation_id,
                    state.candidate_count,
                    state.elite_count,
                    state.selected_parent_count,
                    len(gen.offspring_candidates),
                    best_ic,
                    state.seed,
                ])
        return path

    def export_best_factors(self, run_result: GenerationRunResult, run_id: str) -> Path:
        """Export best factors as CSV."""
        run_dir = self.output_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        path = run_dir / "best_factors.csv"

        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "factor_id",
                "rank",
                "train_ic",
                "train_rank_ic",
                "train_ir",
                "train_coverage",
                "train_turnover",
            ])
            for i, factor in enumerate(run_result.final_elite, start=1):
                writer.writerow([
                    factor.factor_id,
                    i,
                    factor.train_metrics.get("train_ic", ""),
                    factor.train_metrics.get("train_rank_ic", ""),
                    factor.train_metrics.get("train_ir", ""),
                    factor.train_metrics.get("train_coverage", ""),
                    factor.train_metrics.get("train_turnover", ""),
                ])
        return path

    def export_all(self, run_result: GenerationRunResult, run_id: str) -> dict[str, Path]:
        """Export all artifacts."""
        return {
            "audit_trail": self.export_audit_trail(run_result, run_id),
            "generation_summary": self.export_generation_summary(run_result, run_id),
            "best_factors": self.export_best_factors(run_result, run_id),
        }
