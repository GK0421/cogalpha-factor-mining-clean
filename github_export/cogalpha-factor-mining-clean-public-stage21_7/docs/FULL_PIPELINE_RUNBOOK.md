# Full Pipeline Runbook

## Overview

This runbook provides step-by-step instructions for executing the complete CogAlpha factor mining pipeline from initialization to release candidate.

## Prerequisites

- Python 3.10+
- Git
- No real API key required for CI/dry-run/sample modes
- Optional: `DEEPSEEK_API_KEY` environment variable for real LLM runs

## Stage 1: Environment Setup

```bash
# Clone repository
git clone https://github.com/GK0421/cogalpha-factor-mining-clean.git
cd cogalpha-factor-mining-clean

# Install dependencies
pip install -e .

# Verify installation
python -m cogalpha.cli rc-check --config configs/rc_full_pipeline.example.yaml --dry-run
```

## Stage 2: MVP Check

```bash
# Verify basic CLI works
python -m cogalpha.cli run-mvp --config config.example.yaml --dry-run
```

Note: `run-mvp` may not be available in all versions. If not available, skip to Stage 3.

## Stage 3: Real Data + LLM Control (Optional)

```bash
# Dry-run check (no real data needed)
python -m cogalpha.cli run-real --config configs/deepseek.example.yaml --dry-run

# With real data and DeepSeek (requires DEEPSEEK_API_KEY)
export DEEPSEEK_API_KEY=sk-...
python -m cogalpha.cli run-real --config configs/deepseek.example.yaml
```

## Stage 4: Train-Only Evolution

```bash
# Evolution with mock provider (CI-safe)
python -m cogalpha.cli run-evolution --config configs/evolution.example.yaml --provider mock

# Evolution with real DeepSeek (requires API key)
python -m cogalpha.cli run-evolution --config configs/evolution.example.yaml --provider deepseek
```

## Stage 5: Train Evaluation

```bash
# Synthetic evaluation (CI-safe)
python -m cogalpha.cli evaluate-train --config configs/real_train_evaluator.example.yaml --synthetic

# With real data (requires data/ashare_daily.parquet)
python -m cogalpha.cli evaluate-train --config configs/real_train_evaluator.example.yaml
```

## Stage 6: Holdout Audit (No Feedback)

```bash
# Synthetic holdout audit (CI-safe)
python -m cogalpha.cli holdout-audit --config configs/holdout_audit.example.yaml --synthetic

# With real data (requires data/ashare_daily.parquet)
python -m cogalpha.cli holdout-audit --config configs/holdout_audit.example.yaml
```

**Important**: Holdout results are diagnostic only. Do not use them to tune, select, mutate, rank, or discard factors.

## Stage 7: Paper-Grade Reporting

```bash
# Sample report (CI-safe)
python -m cogalpha.cli paper-report --config configs/paper_report.example.yaml --sample

# With real run artifacts
python -m cogalpha.cli paper-report --config configs/paper_report.example.yaml
```

## Stage 8: Release Candidate Check

```bash
# Dry-run check
python -m cogalpha.cli rc-check --config configs/rc_full_pipeline.example.yaml --dry-run

# Sample full pipeline
python -m cogalpha.cli rc-check --config configs/rc_full_pipeline.example.yaml --sample

# Generate manifest
python -m cogalpha.cli rc-manifest --config configs/rc_full_pipeline.example.yaml
```

## Output Directories

| Stage | Output Directory | Git Tracked |
|-------|-----------------|-------------|
| 3 | `outputs/evolution/` | No |
| 4 | `outputs/train_evaluation/` | No |
| 5 | `outputs/holdout_audit/` | No |
| 6 | `outputs/paper_reporting/` | No |
| 7 | `outputs/release_candidate/` | No |

## Sample Data

All sample data is located in `sample_data/`:

- `sample_data/evolution/sample_candidates.json` — Sample factor library for testing

## Security Reminders

- Never commit real API keys
- Never commit real data files
- Never commit outputs or results
- Never include investment advice in reports
- Never use holdout metrics for factor selection

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `DEEPSEEK_API_KEY not set` | Use `--provider mock` or set env var |
| `data/ashare_daily.parquet not found` | Use `--synthetic` or provide real data |
| `pytest skips` | Expected for real provider tests without key |
| `Module not found` | Run `pip install -e .` |

## Limitations

- Synthetic data does not capture real market effects
- Transaction costs not modeled
- Liquidity and capacity not fully modeled
- Results are engineering validation, not empirical proof
- Not investment advice
