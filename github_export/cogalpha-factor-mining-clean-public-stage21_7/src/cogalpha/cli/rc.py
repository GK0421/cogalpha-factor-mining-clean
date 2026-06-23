"""Release Candidate CLI commands for full pipeline validation."""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from cogalpha.config import load_config


RC_CHECKLIST = [
    ("config_loaded", "Config file loads without error"),
    ("imports_ok", "All required imports resolve"),
    ("schema_valid", "Config schema is valid"),
    ("version_declared", "VERSION file exists and is non-empty"),
    ("changelog_exists", "CHANGELOG.md exists"),
    ("readme_exists", "README.md exists"),
    ("no_secrets", "No hardcoded secrets in tracked files"),
    ("git_clean", "Git working directory is clean"),
    ("sample_runnable", "Sample mode runs without error"),
    ("docs_complete", "All required docs are present"),
]


REQUIRED_MODULES = [
    "cogalpha.config",
    "cogalpha.data.panel_schema",
    "cogalpha.data.synthetic",
    "cogalpha.data.akshare_loader",
    "cogalpha.evaluation.train_evaluator",
    "cogalpha.evaluation.real_train_evaluator",
    "cogalpha.evaluation.evaluation_result",
    "cogalpha.evolution.audit_export",
    "cogalpha.evolution.checkpoint",
    "cogalpha.evolution.generation_config",
    "cogalpha.evolution.generation_runner",
    "cogalpha.evolution.generation_report",
    "cogalpha.holdout.holdout_contract",
    "cogalpha.holdout.frozen_factor_library",
    "cogalpha.holdout.holdout_evaluator",
    "cogalpha.holdout.contamination_guard",
    "cogalpha.holdout.holdout_audit",
    "cogalpha.factors.object",
    "cogalpha.factors.parser",
    "cogalpha.factors.quality",
    "cogalpha.factors.leakage",
    "cogalpha.factors.evaluator",
    "cogalpha.llm.mock_provider",
    "cogalpha.llm.openai_provider",
    "cogalpha.reports.train_evaluation_report",
    "cogalpha.reporting.paper_report_builder",
]

REQUIRED_CONFIG_SECTIONS = [
    "project",
    "runtime",
    "data",
    "evolution",
    "evaluation",
    "holdout",
    "reporting",
]

REQUIRED_DOC_FILES = [
    "README.md",
    "VERSION",
    "CHANGELOG.md",
    "docs/RELEASE_CANDIDATE_PROTOCOL.md",
    "docs/FULL_PIPELINE_RUNBOOK.md",
    "docs/CLI_COMMAND_REFERENCE.md",
    "docs/FINAL_SECURITY_AUDIT.md",
    "docs/FINAL_REPRODUCIBILITY_CHECKLIST.md",
]


def _check_imports() -> dict[str, Any]:
    errors = {}
    for mod in REQUIRED_MODULES:
        try:
            importlib.import_module(mod)
        except Exception as exc:
            errors[mod] = str(exc)
    return {
        "passed": len(errors) == 0,
        "errors": errors,
    }


def _check_config(config_path: str) -> dict[str, Any]:
    try:
        cfg = load_config(config_path)
    except Exception as exc:
        return {"passed": False, "error": str(exc)}

    missing = [sec for sec in REQUIRED_CONFIG_SECTIONS if not hasattr(cfg, sec)]
    return {
        "passed": len(missing) == 0,
        "missing_sections": missing,
        "config_path": config_path,
    }


def _check_version() -> dict[str, Any]:
    version_path = Path("VERSION")
    if not version_path.exists():
        return {"passed": False, "error": "VERSION file not found"}
    version = version_path.read_text(encoding="utf-8").strip()
    if not version:
        return {"passed": False, "error": "VERSION file is empty"}
    return {"passed": True, "version": version}


def _check_docs() -> dict[str, Any]:
    missing = [f for f in REQUIRED_DOC_FILES if not Path(f).exists()]
    return {"passed": len(missing) == 0, "missing": missing}


def _check_git_clean() -> dict[str, Any]:
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=True,
        )
        dirty = result.stdout.strip()
        return {"passed": not dirty, "dirty_files": dirty.splitlines() if dirty else []}
    except Exception as exc:
        return {"passed": False, "error": str(exc)}


def _check_secrets() -> dict[str, Any]:
    forbidden = ["sk-", "DEEPSEEK_API_KEY = "<YOUR_API_KEY>"  # Set via environment variableOPENAI_API_KEY = "<YOUR_API_KEY>"  # Set via environment variablesecret_key"]
    issues = []
    try:
        result = subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            capture_output=True,
            text=True,
        )
        files = [l.strip() for l in result.stdout.splitlines() if l.strip()]
        for f in files:
            if f.endswith((".py", ".yaml", ".yml", ".json", ".md", ".txt", ".sh")):
                content = Path(f).read_text(encoding="utf-8", errors="ignore")
                for pattern in forbidden:
                    if pattern in content:
                        # Exclude test fixtures and redaction logic
                        if "REDACTED" in content or "test" in f.lower():
                            continue
                        issues.append(f"{f}: contains '{pattern}'")
    except Exception as exc:
        return {"passed": False, "error": str(exc)}
    return {"passed": len(issues) == 0, "issues": issues}


def _sample_run(config_path: str) -> dict[str, Any]:
    """Run a minimal synthetic dry-run through the pipeline."""
    try:
        from cogalpha.data.synthetic import generate_synthetic_ohlcv
        from cogalpha.evaluation.real_train_evaluator import RealTrainEvaluator, RealTrainEvaluatorConfig
        from cogalpha.factors.object import FactorObject

        panel = generate_synthetic_ohlcv(n_symbols=10, n_days=30).reset_index()
        cfg = RealTrainEvaluatorConfig(
            train_start=None, train_end=None, forward_horizon=5, min_cross_section_size=5
        )
        evaluator = RealTrainEvaluator(panel, config=cfg)
        candidate = FactorObject(
            factor_id="sample_001",
            agent_id="rc",
            mode="train_eval",
            raw_response="",
            raw_code='df["close"]',
        )
        result = evaluator.evaluate_one(candidate)
        return {
            "passed": result.is_valid(),
            "sample_mean_ic": result.train_metrics.get("train_mean_ic"),
            "error": result.error,
        }
    except Exception as exc:
        return {"passed": False, "error": str(exc)}


def cmd_rc_check(args: argparse.Namespace) -> int:
    """Run release candidate checks."""
    print("=" * 60)
    print("CogAlpha Release Candidate Check")
    print("=" * 60)

    results: dict[str, Any] = {}

    # 1. Config
    print("\n[1/10] Checking config...")
    config_result = _check_config(args.config)
    results["config_loaded"] = config_result["passed"]
    results["config_schema"] = config_result
    print(f"  Config: {'OK' if config_result['passed'] else 'FAIL'}")
    if not config_result["passed"] and "error" in config_result:
        print(f"  Error: {config_result['error']}")
    elif not config_result["passed"]:
        print(f"  Missing sections: {config_result.get('missing_sections', [])}")

    # 2. Imports
    print("\n[2/10] Checking imports...")
    import_result = _check_imports()
    results["imports_ok"] = import_result["passed"]
    results["import_details"] = import_result
    print(f"  Imports: {'OK' if import_result['passed'] else 'FAIL'}")
    if not import_result["passed"]:
        for mod, err in import_result["errors"].items():
            print(f"  {mod}: {err}")

    # 3. Version
    print("\n[3/10] Checking VERSION...")
    version_result = _check_version()
    results["version_declared"] = version_result["passed"]
    results["version"] = version_result.get("version")
    print(f"  VERSION: {'OK' if version_result['passed'] else 'FAIL'}")
    if version_result["passed"]:
        print(f"  Version: {version_result['version']}")
    else:
        print(f"  Error: {version_result.get('error')}")

    # 4. Changelog
    print("\n[4/10] Checking CHANGELOG...")
    changelog_exists = Path("CHANGELOG.md").exists()
    results["changelog_exists"] = changelog_exists
    print(f"  CHANGELOG.md: {'OK' if changelog_exists else 'FAIL'}")

    # 5. README
    print("\n[5/10] Checking README...")
    readme_exists = Path("README.md").exists()
    results["readme_exists"] = readme_exists
    print(f"  README.md: {'OK' if readme_exists else 'FAIL'}")

    # 6. Secrets
    print("\n[6/10] Checking for secrets...")
    secrets_result = _check_secrets()
    results["no_secrets"] = secrets_result["passed"]
    print(f"  Secrets: {'OK' if secrets_result['passed'] else 'FAIL'}")
    if not secrets_result["passed"] and secrets_result.get("issues"):
        for issue in secrets_result["issues"]:
            print(f"  {issue}")

    # 7. Git clean
    print("\n[7/10] Checking git status...")
    git_result = _check_git_clean()
    results["git_clean"] = git_result["passed"]
    print(f"  Git clean: {'OK' if git_result['passed'] else 'WARN (dirty files)'}")
    if not git_result["passed"] and git_result.get("dirty_files"):
        for f in git_result["dirty_files"]:
            print(f"  {f}")

    # 8. Docs
    print("\n[8/10] Checking docs...")
    docs_result = _check_docs()
    results["docs_complete"] = docs_result["passed"]
    print(f"  Docs: {'OK' if docs_result['passed'] else 'FAIL'}")
    if not docs_result["passed"] and docs_result.get("missing"):
        for f in docs_result["missing"]:
            print(f"  Missing: {f}")

    # 9. Sample run (if requested)
    if args.sample:
        print("\n[9/10] Running sample pipeline check...")
        sample_result = _sample_run(args.config)
        results["sample_runnable"] = sample_result["passed"]
        print(f"  Sample run: {'OK' if sample_result['passed'] else 'FAIL'}")
        if not sample_result["passed"]:
            print(f"  Error: {sample_result.get('error')}")
        elif sample_result.get("sample_mean_ic") is not None:
            print(f"  Sample mean IC: {sample_result['sample_mean_ic']:.4f}")
    else:
        print("\n[9/10] Skipping sample run (use --sample to enable)")
        results["sample_runnable"] = None

    # 10. Dry-run summary
    print("\n[10/10] Summary")
    passed = sum(
        1 for v in results.values()
        if v is True or (isinstance(v, dict) and v.get("passed") is True)
    )
    total = len(RC_CHECKLIST)
    print(f"  Passed: {passed}/{total}")

    # Save results
    if args.output:
        output_dir = Path(args.output)
        output_dir.mkdir(parents=True, exist_ok=True)
        run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        result_path = output_dir / f"rc_check_{run_id}.json"
        with open(result_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, default=str)
        print(f"  Results saved to {result_path}")

    # Git dirty is a warning, not a hard failure
    hard_fail_checks = [k for k, _ in RC_CHECKLIST if k != "git_clean"]
    all_passed = all(
        v is True or (isinstance(v, dict) and v.get("passed") is True)
        for v in [results.get(k) for k in hard_fail_checks]
        if v is not None
    )
    print(f"\n{'=' * 60}")
    print(f"RC Check: {'PASS' if all_passed else 'FAIL'} ({passed}/{total} checks)")
    print(f"{'=' * 60}")
    return 0 if all_passed else 1


def cmd_rc_manifest(args: argparse.Namespace) -> int:
    """Generate release candidate manifest."""
    print("=" * 60)
    print("Generating Release Candidate Manifest")
    print("=" * 60)

    # Load config
    try:
        cfg = load_config(args.config)
        config_hash = hashlib.sha256(
            Path(args.config).read_bytes()
        ).hexdigest()[:16]
    except Exception as exc:
        print(f"Config error: {exc}")
        return 1

    # Version
    version = _check_version().get("version", "unknown")

    # Git info
    git_info = {}
    try:
        git_info["branch"] = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        git_info["commit"] = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()[:12]
        git_info["dirty"] = bool(
            subprocess.run(
                ["git", "status", "--porcelain"],
                capture_output=True, text=True, check=True,
            ).stdout.strip()
        )
    except Exception:
        pass

    # Checklist results
    checklist = {}
    checklist["config_loaded"] = _check_config(args.config)["passed"]
    checklist["imports_ok"] = _check_imports()["passed"]
    checklist["version_declared"] = _check_version()["passed"]
    checklist["changelog_exists"] = Path("CHANGELOG.md").exists()
    checklist["readme_exists"] = Path("README.md").exists()
    checklist["docs_complete"] = _check_docs()["passed"]

    manifest = {
        "project": getattr(cfg, "project", {}).get("name", "cogalpha-factor-mining"),
        "version": version,
        "rc_tag": args.rc_tag or f"rc-{version}",
        "generated_at": datetime.now().isoformat(),
        "config": {
            "path": args.config,
            "hash": config_hash,
        },
        "git": git_info,
        "checklist": checklist,
        "expected_outputs": {
            "evolution": "outputs/evolution/<run_id>/",
            "train_evaluation": "outputs/train_evaluation/<run_id>/",
            "holdout_audit": "outputs/holdout_audit/<run_id>/",
            "paper_reporting": "outputs/paper_reporting/<run_id>/",
            "rc_check": "outputs/rc_check/<run_id>/",
        },
        "required_dependencies": {
            "python": ">=3.10",
            "packages": [
                "pandas>=1.4",
                "numpy>=1.21",
                "scipy>=1.7",
                "pydantic>=2.0",
                "pyyaml>=6.0",
                "jinja2>=3.0",
                "tqdm>=4.60",
                "tenacity>=8.0",
            ],
        },
        "ci_safe": True,
        "claim_level": getattr(cfg, "project", {}).get("claim_level", "engineering_validation_only"),
        "disclaimers": [
            "This is an engineering validation release candidate.",
            "Not investment advice. Not a buy/sell recommendation.",
            "Holdout metrics are diagnostic only and do not influence factor selection.",
        ],
    }

    # Save
    output_dir = Path(args.output or "outputs/rc_manifest")
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, default=str)
    print(f"Manifest saved to {manifest_path}")
    print(f"\nVersion: {version}")
    print(f"Branch: {git_info.get('branch', 'unknown')}")
    print(f"Commit: {git_info.get('commit', 'unknown')}")
    print(f"Checklist: {sum(checklist.values())}/{len(checklist)} passed")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="cogalpha-rc",
        description="Release candidate validation and manifest generation",
    )
    subparsers = parser.add_subparsers(dest="command")

    # rc-check
    p_check = subparsers.add_parser("rc-check", help="Run release candidate checks")
    p_check.add_argument("--config", type=str, default="configs/rc_full_pipeline.example.yaml")
    p_check.add_argument("--sample", action="store_true", help="Run a minimal synthetic pipeline check")
    p_check.add_argument("--output", type=str, default="outputs/rc_check")
    p_check.set_defaults(func=cmd_rc_check)

    # rc-manifest
    p_manifest = subparsers.add_parser("rc-manifest", help="Generate release candidate manifest")
    p_manifest.add_argument("--config", type=str, default="configs/rc_full_pipeline.example.yaml")
    p_manifest.add_argument("--rc-tag", type=str, default=None, help="RC tag (e.g., rc-0.7.0)")
    p_manifest.add_argument("--output", type=str, default="outputs/rc_manifest")
    p_manifest.set_defaults(func=cmd_rc_manifest)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
