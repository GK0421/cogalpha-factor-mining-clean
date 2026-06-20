"""CLI for holdout audit.

Usage:
    python -m cogalpha.cli holdout-audit --config configs/holdout_audit.example.yaml --synthetic
    python -m cogalpha.cli holdout-audit --config configs/holdout_audit.example.yaml --dry-run
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import numpy as np

from cogalpha.holdout.holdout_contract import HoldoutContract
from cogalpha.holdout.frozen_factor_library import FrozenFactorLibrary
from cogalpha.holdout.holdout_evaluator import HoldoutEvaluator, HoldoutEvaluatorConfig
from cogalpha.holdout.holdout_audit import HoldoutAudit
from cogalpha.data.panel_schema import PanelSchemaValidator
from cogalpha.factors.object import FactorObject


def _build_synthetic_panel(n_dates: int = 60, n_symbols: int = 50) -> pd.DataFrame:
    """Build synthetic panel for CI/demo."""
    np.random.seed(42)
    dates = pd.date_range("2020-01-01", periods=n_dates, freq="B")
    symbols = [f"S{i:04d}" for i in range(n_symbols)]
    rows = []
    for date in dates:
        for symbol in symbols:
            close = 10 + np.random.randn()
            rows.append({
                "date": date,
                "symbol": symbol,
                "open": close * 0.99,
                "high": close * 1.02,
                "low": close * 0.98,
                "close": close,
                "volume": int(1e6 + np.random.randint(0, 1e6)),
            })
    return pd.DataFrame(rows)


def _load_factor_library(path: str) -> FrozenFactorLibrary:
    """Load factor library from JSON or JSONL."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Factor library not found: {path}")
    if p.suffix == ".jsonl":
        return FrozenFactorLibrary.from_jsonl(p)
    return FrozenFactorLibrary.from_json(p)


def main():
    parser = argparse.ArgumentParser(description="Holdout audit (no feedback)")
    parser.add_argument("--config", type=str, default="configs/holdout_audit.example.yaml")
    parser.add_argument("--factor-library", type=str, default="sample_data/evolution/sample_candidates.json")
    parser.add_argument("--synthetic", action="store_true", help="Use synthetic panel data")
    parser.add_argument("--dry-run", action="store_true", help="Check contract and library only")
    parser.add_argument("--output", type=str, default="outputs/holdout_audit")
    args = parser.parse_args()

    # Load factor library
    try:
        library = _load_factor_library(args.factor_library)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    print(f"Loaded factor library: {len(library)} factors, hash={library.library_hash}")

    # Build contract (default for demo)
    contract = HoldoutContract(
        train_start="2011-01-01",
        train_end="2019-12-31",
        holdout_start="2020-01-01",
        holdout_end="2020-12-31",
        factor_library_hash=library.library_hash,
        no_feedback=True,
    )
    print(f"Holdout contract validated: {contract.train_end} -> {contract.holdout_start}")

    if args.dry_run:
        print("Dry run: contract and library loaded successfully")
        print(f"Audit run ID: {contract.audit_run_id}")
        return 0

    # Load or build panel data
    if args.synthetic:
        print("Using synthetic panel data")
        panel = _build_synthetic_panel()
    else:
        data_path = Path("data/ashare_daily.parquet")
        if data_path.exists():
            panel = pd.read_parquet(data_path)
            print(f"Loaded real panel data: {len(panel)} rows")
        else:
            print(f"Real data not found at {data_path}, falling back to synthetic")
            panel = _build_synthetic_panel()

    # Validate schema
    validator = PanelSchemaValidator()
    schema_report = validator.validate(panel)
    if not schema_report.is_valid:
        print(f"Schema validation failed: {schema_report.errors}", file=sys.stderr)
        return 1

    # Config
    eval_config = HoldoutEvaluatorConfig(
        forward_horizon=5,
        min_cross_section_size=30,
        quantile_count=5,
    )

    # Run audit
    audit = HoldoutAudit(
        panel_data=panel,
        contract=contract,
        config=eval_config,
        output_root=args.output,
    )
    summary = audit.run(library)

    print(f"Audit complete: {summary['audit_run_id']}")
    print(f"Valid factors: {summary['valid_count']}/{summary['factor_count']}")
    print(f"Contamination guard passed: {summary['contamination_guard_passed']}")
    print(f"Output: {summary['output_dir']}")
    print(f"Report: {summary['report_path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
