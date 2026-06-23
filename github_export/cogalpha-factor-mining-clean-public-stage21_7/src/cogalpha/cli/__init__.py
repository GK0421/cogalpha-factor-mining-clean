"""CLI commands for factor mining operations."""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path

import numpy as np

from cogalpha.config import load_config
from cogalpha.data.synthetic import generate_synthetic_ohlcv, save_synthetic, load_synthetic
from cogalpha.data.validator import DataValidator
from cogalpha.data import akshare_loader
from cogalpha.llm.mock_provider import MockLLMProvider
from cogalpha.llm.openai_provider import OpenAICompatibleProvider
from cogalpha.factors.parser import FactorParser
from cogalpha.factors.quality import QualityChecker
from cogalpha.factors.leakage import LeakageDetector
from cogalpha.factors.evaluator import FactorEvaluator
from cogalpha.reports.report_writer import ReportWriter
from cogalpha.reports.audit_report import AuditReportWriter
from cogalpha.agents.agent import AgentRegistry
from cogalpha.experiments.runner import ExperimentRunner
from cogalpha.cli.paper_report import run_from_args as paper_report_run_from_args
from cogalpha.cli.rc import cmd_rc_check, cmd_rc_manifest


def _get_llm_provider(config):
    """Create LLM provider based on config."""
    provider_name = config.api.provider.lower()
    if provider_name == "mock":
        return MockLLMProvider()
    elif provider_name in ("openai", "deepseek", "qwen"):
        # Map provider name to config section
        if provider_name == "openai":
            cfg = config.api.openai
        elif provider_name == "deepseek":
            cfg = config.api.deepseek
        elif provider_name == "qwen":
            cfg = config.api.qwen
        else:
            cfg = config.api.openai

        api_key = cfg.api_key
        if not api_key or api_key.startswith("${"):
            raise ValueError(
                f"API key for provider '{provider_name}' is not set. "
                f"Please set it via environment variable or in .env file."
            )
        return OpenAICompatibleProvider(
            api_key=api_key,
            base_url=cfg.base_url,
            model=cfg.model,
            max_concurrent=cfg.max_concurrent_requests,
            max_tokens=cfg.max_tokens,
            timeout=cfg.timeout,
            temperature=cfg.temperature,
        )
    else:
        raise ValueError(f"Unknown provider: {provider_name}")


def cmd_init(args):
    """Create default project directories."""
    dirs = ["data", "results", "logs", "prompts"]
    for d in dirs:
        Path(d).mkdir(parents=True, exist_ok=True)
    print("Initialized directories:", ", ".join(dirs))


def cmd_validate_data(args):
    """Load data and validate with DataValidator."""
    config = load_config(args.config)
    data_path = config.data.path
    if not Path(data_path).exists():
        print(f"Data file not found at {data_path}. Generating synthetic data...")
        df = generate_synthetic_ohlcv()
        save_synthetic(df, data_path)
    df = load_synthetic(data_path)
    validator = DataValidator(df)
    report = validator.anomaly_report()
    print("Validation report:")
    for section, details in report.items():
        print(f"  {section}: {details}")
    ok = report["ohlcv"]["has_all_columns"] and report["ohlcv"].get("high_valid", False) and report["ohlcv"].get("low_valid", False)
    sys.exit(0 if ok else 1)


def cmd_download_data(args):
    """Download real A-share data using AKShare and save to data/."""
    config = load_config(args.config)
    data_cfg = config.data
    path = Path(data_cfg.path)
    path.parent.mkdir(parents=True, exist_ok=True)

    print(f"Downloading real A-share data via AKShare...")
    start_date = data_cfg.train_start.replace("-", "")
    test_end = data_cfg.test_end.replace("-", "")
    df = akshare_loader.fetch_ashare_daily(
        start_date=start_date,
        end_date=test_end,
        symbols=getattr(data_cfg, "symbols", None),
        adj=getattr(data_cfg, "adjust", "qfq"),
    )
    akshare_loader.save_to_parquet(df, str(path))
    print(f"Saved {len(df)} rows to {path}")


def cmd_run_mvp(args):
    """Run the full MVP pipeline."""
    config = load_config(args.config)
    data_path = config.data.path

    if args.seed is not None:
        np.random.seed(args.seed)
        random.seed(args.seed)
        print(f"Random seed set to {args.seed}")

    # 1. Generate/load synthetic data
    if not Path(data_path).exists():
        print(f"Generating synthetic data -> {data_path}")
        df = generate_synthetic_ohlcv(
            symbols=config.data.symbols,
            start_date=config.data.train_start,
            end_date=config.data.test_end,
        )
        save_synthetic(df, data_path)
    else:
        df = load_synthetic(data_path)
    print(f"Loaded data: {len(df)} rows")

    # 2. Select LLM provider based on config
    print(f"Using LLM provider: {config.api.provider}")
    llm = _get_llm_provider(config)
    agents = AgentRegistry(llm_provider=llm)
    raw_outputs = agents.generate_batch(batch_size=config.evolution.initial_population_size)
    print(f"Generated {len(raw_outputs)} raw factor outputs")

    # 3. Parse factors
    all_factors = []
    for raw in raw_outputs:
        parsed = FactorParser.parse_to_objects(raw, agent_id="mock")
        all_factors.extend(parsed)
    print(f"Parsed {len(all_factors)} factors")

    # 4. Quality check + 5. Leakage check
    qc = QualityChecker()
    ld = LeakageDetector()
    valid_factors = []
    for f in all_factors:
        if qc.check(f) and ld.check(f):
            valid_factors.append(f)
    print(f"Valid factors after checks: {len(valid_factors)}")

    # 6. Evaluate valid factors
    evaluator = FactorEvaluator(
        df=df,
        train_start=config.data.train_start,
        train_end=config.data.train_end,
        test_start=config.data.test_start,
        test_end=config.data.test_end,
    )
    for f in valid_factors:
        evaluator.evaluate_factor(f)
        if f.status == "invalid":
            continue
        # Elite threshold: composite_score > 0.15
        if f.metrics.get("composite_score", 0) > 0.15:
            f.status = "elite"
        else:
            f.status = "valid"
    evaluated_count = len([f for f in valid_factors if f.status != "invalid"])
    print(f"Evaluated {evaluated_count} factors")

    # 7. Save reports
    output_dir = Path(config.paths.final_library)
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "factor_report.md"
    csv_path = output_dir / "factor_metrics.csv"
    ReportWriter.write_factor_report(all_factors, str(report_path))
    ReportWriter.write_metrics_csv(all_factors, str(csv_path))
    print(f"Reports saved to {output_dir}")


def cmd_run_evolution(args):
    """Run train-only evolution pipeline.

    This is a dedicated entry point for the evolution loop that:
    1. Loads real data
    2. Generates factor candidates via LLM
    3. Runs quality + leakage checks
    4. Evaluates on train period only
    5. Outputs factor library and manifest
    """
    from dotenv import load_dotenv
    load_dotenv()
    from cogalpha.experiments.runner import ExperimentRunner
    from cogalpha.config import load_config

    config = load_config(args.config)
    runner = ExperimentRunner(config)
    if args.seed is not None:
        runner.set_seed(args.seed)
    result = runner.run(run_id=getattr(args, 'run_id', None), dry_run=args.dry_run)
    print(f"Evolution run completed: {result['run_id']}")
    if result.get('dry_run'):
        print("Dry run mode — no API calls were made.")
    return 0


def cmd_holdout(args):
    """Run independent holdout audit (no feedback)."""
    from cogalpha.cli.holdout import main as holdout_main
    import sys
    # Reconstruct argv for holdout_main
    argv = ["holdout"]
    if args.config:
        argv.extend(["--config", args.config])
    if args.factor_library:
        argv.extend(["--factor-library", args.factor_library])
    if args.synthetic:
        argv.append("--synthetic")
    if args.dry_run:
        argv.append("--dry-run")
    if args.output:
        argv.extend(["--output", args.output])
    sys.argv = argv
    return holdout_main()


def cmd_run_real(args):
    """Run the full pipeline with real data and a real LLM provider."""
    config = load_config(args.config)

    # Force real data source and provider if not explicitly set
    if getattr(config.data, "source", "synthetic") == "synthetic":
        print("Note: config data.source is 'synthetic'. For real data, set source to 'akshare'.")

    if config.api.provider == "mock":
        print("Warning: provider is 'mock' in config. For real runs, set provider to 'deepseek'.")

    runner = ExperimentRunner(config)
    if args.seed is not None:
        runner.set_seed(args.seed)
    result = runner.run(run_id=args.run_id, dry_run=args.dry_run)
    print(f"Run completed: {result['run_id']}")
    if result.get('dry_run'):
        print("Dry run mode — no API calls were made.")


def cmd_audit_run(args):
    """Print the manifest and available reports for a given run."""
    run_dir = Path("results/experiments") / args.run_id
    if not run_dir.exists():
        print(f"Run directory not found: {run_dir}")
        sys.exit(1)

    manifest_path = run_dir / "manifest.json"
    if manifest_path.exists():
        print("=== Manifest ===")
        print(manifest_path.read_text(encoding="utf-8"))
    else:
        print("No manifest.json found.")

    print("\n=== Available Reports ===")
    for f in sorted(run_dir.iterdir()):
        if f.is_file():
            print(f"  {f.name} ({f.stat().st_size} bytes)")


def cmd_list_runs(args):
    """List all experiment directories in results/experiments/."""
    experiments_dir = Path("results/experiments")
    if not experiments_dir.exists():
        print("No experiments directory found.")
        sys.exit(1)

    runs = [d for d in experiments_dir.iterdir() if d.is_dir()]
    if not runs:
        print("No experiment runs found.")
        sys.exit(1)

    print(f"{'Run ID':<25} {'Status':<12} {'Factors':<10}")
    print("-" * 50)
    for run in sorted(runs, key=lambda x: x.name):
        manifest_path = run / "manifest.json"
        status = "unknown"
        num_factors = "?"
        if manifest_path.exists():
            try:
                data = json.loads(manifest_path.read_text(encoding="utf-8"))
                status = data.get("status", "unknown")
                num_factors = str(data.get("num_factors_generated", "?"))
            except Exception:
                pass
        print(f"{run.name:<25} {status:<12} {num_factors:<10}")


def cmd_report(args):
    """Generate reports from existing results."""
    output_dir = Path("./results/final_factor_library/")
    csv_path = output_dir / "factor_metrics.csv"
    if not csv_path.exists():
        print("No existing results found. Run 'run-mvp' first.")
        sys.exit(1)
    print(f"Report would be regenerated from {csv_path}")
    print("Done.")


def main():
    parser = argparse.ArgumentParser(prog="cogalpha", description="CogAlpha factor mining CLI")
    subparsers = parser.add_subparsers(dest="command")

    # init
    p_init = subparsers.add_parser("init", help="Create default project directories")
    p_init.set_defaults(func=cmd_init)

    # validate-data
    p_validate = subparsers.add_parser("validate-data", help="Load and validate data")
    p_validate.add_argument("--config", required=True, help="Path to config YAML")
    p_validate.set_defaults(func=cmd_validate_data)

    # download-data
    p_download = subparsers.add_parser("download-data", help="Download real A-share data via AKShare")
    p_download.add_argument("--config", required=True, help="Path to config YAML")
    p_download.set_defaults(func=cmd_download_data)

    # run-mvp
    p_run = subparsers.add_parser("run-mvp", help="Run the full MVP pipeline")
    p_run.add_argument("--config", required=True, help="Path to config YAML")
    p_run.add_argument("--seed", type=int, default=None, help="Random seed for reproducibility")
    p_run.set_defaults(func=cmd_run_mvp)

    # run-real
    p_run_real = subparsers.add_parser("run-real", help="Run the full pipeline with real data and LLM")
    p_run_real.add_argument("--config", required=True, help="Path to config YAML")
    p_run_real.add_argument("--run-id", default=None, help="Optional run ID (defaults to timestamp)")
    p_run_real.add_argument("--seed", type=int, default=None, help="Random seed for reproducibility")
    p_run_real.add_argument("--dry-run", action="store_true", help="Render prompts only, do not call API")
    p_run_real.set_defaults(func=cmd_run_real)

    # audit-run
    p_audit = subparsers.add_parser("audit-run", help="Print manifest and reports for a run")
    p_audit.add_argument("--run-id", required=True, help="Experiment run ID")
    p_audit.set_defaults(func=cmd_audit_run)

    # list-runs
    p_list = subparsers.add_parser("list-runs", help="List all experiment runs")
    p_list.set_defaults(func=cmd_list_runs)

    # report
    p_report = subparsers.add_parser("report", help="Generate reports from existing results")
    p_report.set_defaults(func=cmd_report)

    # paper-report
    p_paper = subparsers.add_parser("paper-report", help="Generate paper-grade reproducibility report")
    p_paper.add_argument("--config", type=str, default="", help="Path to config YAML")
    p_paper.add_argument("--run-id", type=str, default="paper_report_default", help="Run ID")
    p_paper.add_argument("--sample", action="store_true", help="Use sample mode with synthetic data")
    p_paper.add_argument("--output-root", type=str, default="outputs/paper_reporting", help="Output root directory")
    p_paper.add_argument("--dry-run", action="store_true", help="Print config and exit without generating")
    p_paper.set_defaults(func=paper_report_run_from_args)

    # rc-check
    p_rc_check = subparsers.add_parser("rc-check", help="Run release candidate checks")
    p_rc_check.add_argument("--config", type=str, default="configs/rc_full_pipeline.example.yaml")
    p_rc_check.add_argument("--sample", action="store_true", help="Run a minimal synthetic pipeline check")
    p_rc_check.add_argument("--output", type=str, default="outputs/rc_check")
    p_rc_check.set_defaults(func=cmd_rc_check)

    # rc-manifest
    p_rc_manifest = subparsers.add_parser("rc-manifest", help="Generate release candidate manifest")
    p_rc_manifest.add_argument("--config", type=str, default="configs/rc_full_pipeline.example.yaml")
    p_rc_manifest.add_argument("--rc-tag", type=str, default=None, help="RC tag (e.g., rc-0.7.0)")
    p_rc_manifest.add_argument("--output", type=str, default="outputs/rc_manifest")
    p_rc_manifest.set_defaults(func=cmd_rc_manifest)

    # holdout
    p_holdout = subparsers.add_parser("holdout", help="Run independent holdout audit (no feedback)")
    p_holdout.add_argument("--config", type=str, default="configs/holdout_audit.example.yaml")
    p_holdout.add_argument("--factor-library", type=str, default="sample_data/evolution/sample_candidates.json")
    p_holdout.add_argument("--synthetic", action="store_true", help="Use synthetic panel data")
    p_holdout.add_argument("--dry-run", action="store_true", help="Check contract and library only")
    p_holdout.add_argument("--output", type=str, default="outputs/holdout_audit")
    p_holdout.set_defaults(func=cmd_holdout)

    # run-evolution
    p_evolve = subparsers.add_parser("run-evolution", help="Run train-only evolution pipeline")
    p_evolve.add_argument("--config", required=True, help="Path to config YAML")
    p_evolve.add_argument("--seed", type=int, default=None, help="Random seed")
    p_evolve.add_argument("--dry-run", action="store_true", help="Render prompts only, no API calls")
    p_evolve.add_argument("--output", type=str, default="results/experiments", help="Output directory")
    p_evolve.set_defaults(func=cmd_run_evolution)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)
    args.func(args)


if __name__ == "__main__":
    main()
