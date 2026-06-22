"""CLI for paper-grade reporting and reproducibility package.

Usage:
    python -m cogalpha.cli paper-report --config configs/paper_report.example.yaml --sample
    python -m cogalpha.cli paper-report --run-id my_run --sample
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

from cogalpha.reporting.paper_report_config import PaperReportConfig
from cogalpha.reporting.paper_report_builder import PaperReportBuilder


def _build_sample_config(run_id: str, output_root: str = "outputs/paper_reporting") -> PaperReportConfig:
    """Build a sample config with synthetic data and sample factor library."""
    return PaperReportConfig(
        run_id=run_id,
        output_root=output_root,
        title="CogAlpha Sample Paper Report",
        authors=["Research Team"],
        institution="CogAlpha Lab",
        paper_version="0.1.0",
        sample_mode=True,
        data_source="synthetic",
        factor_library_path="sample_data/evolution/sample_candidates.json",
        git_commit="unknown",
        seeds={"numpy": 42, "random": 42},
    )


def run_from_args(args: Any) -> int:
    """Execute paper report generation from parsed CLI args."""
    if args.config:
        with open(args.config, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
        config = PaperReportConfig.from_dict(raw)
    elif args.sample:
        config = _build_sample_config(args.run_id, output_root=args.output_root)
    else:
        config = PaperReportConfig(run_id=args.run_id, output_root=args.output_root)

    if args.dry_run:
        print("Dry run — config:")
        print(json.dumps(config.to_dict(), indent=2, ensure_ascii=False))
        return 0

    builder = PaperReportBuilder(config=config)
    summary = builder.build()

    print(f"Paper report generated: {summary['run_id']}")
    print(f"Output directory: {summary['output_dir']}")
    print("Generated files:")
    for key, path in summary["generated"].items():
        print(f"  {key}: {path}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Generate paper-grade reproducibility report")
    parser.add_argument("--config", type=str, default="", help="Path to config YAML")
    parser.add_argument("--run-id", type=str, default="paper_report_default", help="Run ID")
    parser.add_argument("--sample", action="store_true", help="Use sample mode with synthetic data")
    parser.add_argument("--output-root", type=str, default="outputs/paper_reporting", help="Output root directory")
    parser.add_argument("--dry-run", action="store_true", help="Print config and exit without generating")
    args = parser.parse_args()
    sys.exit(run_from_args(args))


if __name__ == "__main__":
    main()
