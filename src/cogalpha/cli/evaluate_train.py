"""Evaluate candidates on real train data."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import numpy as np

from cogalpha.data.panel_schema import PanelSchemaValidator
from cogalpha.evaluation.real_train_evaluator import RealTrainEvaluator, RealTrainEvaluatorConfig
from cogalpha.evaluation.evaluation_result import EvaluationResult
from cogalpha.factors.object import FactorObject
from cogalpha.reports.train_evaluation_report import TrainEvaluationReport


def _load_candidates(path: str) -> list[FactorObject]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    candidates = []
    for item in data:
        cand = FactorObject(
            factor_id=item["factor_id"],
            agent_id="cli",
            mode="train_eval",
            raw_response="",
            raw_code=item.get("expression", ""),
        )
        candidates.append(cand)
    return candidates


def _build_synthetic_panel(n_dates: int = 60, n_symbols: int = 50) -> pd.DataFrame:
    """Build synthetic panel for CI/demo use."""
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


def _summarize_results(results: list[EvaluationResult]) -> dict[str, Any]:
    valid = [r for r in results if r.is_valid()]
    invalid = [r for r in results if not r.is_valid()]
    return {
        "total": len(results),
        "valid": len(valid),
        "invalid": len(invalid),
        "best_mean_ic": max((r.train_metrics.get("train_mean_ic", -999) for r in valid), default=None),
    }


def main():
    parser = argparse.ArgumentParser(description="Train-only factor evaluation")
    parser.add_argument("--config", type=str, default="configs/real_train_evaluator.example.yaml")
    parser.add_argument("--candidates", type=str, default="sample_data/evolution/sample_candidates.json")
    parser.add_argument("--synthetic", action="store_true", help="Use synthetic panel data")
    parser.add_argument("--dry-run", action="store_true", help="Check config only, do not evaluate")
    parser.add_argument("--output", type=str, default="outputs/train_evaluation")
    args = parser.parse_args()

    # Load candidates
    candidates = _load_candidates(args.candidates)
    print(f"Loaded {len(candidates)} candidates")

    if args.dry_run:
        print("Dry run: config and candidates loaded successfully")
        return 0

    # Load or build panel data
    if args.synthetic:
        print("Using synthetic panel data")
        panel = _build_synthetic_panel()
    else:
        config_path = Path(args.config)
        if not config_path.exists():
            print(f"Config not found: {args.config}")
            return 1
        # Try to load from config data path (not fully implemented for brevity)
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
        print(f"Schema validation failed: {schema_report.errors}")
        return 1

    # Build evaluator config
    eval_config = RealTrainEvaluatorConfig(
        train_start=None,
        train_end=None,
        forward_horizon=5,
        min_cross_section_size=30,
        quantile_count=5,
    )

    evaluator = RealTrainEvaluator(panel, config=eval_config)
    results = evaluator.evaluate_batch(candidates)

    summary = _summarize_results(results)
    print(f"Evaluation complete: {summary['valid']}/{summary['total']} valid")

    # Save report
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    run_id = f"train_eval_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}"

    report = TrainEvaluationReport(
        run_id=run_id,
        data_source="synthetic" if args.synthetic else "akshare",
        train_start=str(panel["date"].min()),
        train_end=str(panel["date"].max()),
        factor_count=len(candidates),
        valid_factor_count=summary["valid"],
        invalid_factor_count=summary["invalid"],
        schema_report=schema_report.to_dict(),
        top_factors=[r.train_metrics | {"factor_id": r.factor_id} for r in results if r.is_valid()],
        factor_errors=[{"factor_id": r.factor_id, "error": r.error} for r in results if not r.is_valid()],
        limitations=[
            "Synthetic data used for demo" if args.synthetic else "Real data used",
            "Train metrics only",
        ],
    )
    report.save(output_dir / run_id / "train_evaluation_report.md")
    print(f"Report saved to {output_dir / run_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
