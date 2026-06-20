# Stage 4: Real A-Share Train Evaluator

## Overview

Stage 4 introduces the **RealTrainEvaluator**, a production-ready train-only evaluation pipeline for A-share factor mining. It connects real (or synthetic) panel data → factor sandbox execution → cross-sectional IC/RankIC/ICIR → quantile group returns → coverage/turnover diagnostics, all under a strict **train-only contract** that forbids any holdout or OOS metrics from entering the evolution loop.

## Architecture

```
Panel Data (OHLCV)
       ↓
PanelSchemaValidator
       ↓
Forward Returns (compute_forward_returns)
       ↓
Train Period Filter + Leakage Prevention
       ↓
FactorExecutor (sandboxed, fwd_/test_/holdout_ stripped)
       ↓
Winsorization + Neutralization (optional)
       ↓
CrossSectionalMetrics (IC, RankIC, ICIR, t-stat)
       ↓
GroupReturns (quantile long-short, monotonicity)
       ↓
Coverage / Missing / Turnover
       ↓
EvaluationResult (train_* metrics only)
```

## Modules

### Data Layer (`src/cogalpha/data/`)

| Module | Purpose |
|--------|---------|
| `panel_schema.py` | Validates required columns, duplicates, numeric types, negative close/volume |
| `returns.py` | Computes forward returns by symbol; drops unavailable returns near train_end |

### Evaluation Layer (`src/cogalpha/evaluation/`)

| Module | Purpose |
|--------|---------|
| `factor_executor.py` | Sandboxed execution with forbidden patterns (eval, exec, open, os, subprocess, etc.) |
| `cross_sectional_metrics.py` | Daily Pearson IC, Spearman RankIC, ICIR, positive-IC ratio, t-stat |
| `group_return.py` | Quantile group mean returns, long-short spread, monotonicity score |
| `turnover.py` | Coverage, missing rate, daily coverage, turnover estimate, factor std, unique ratio |
| `winsorize.py` | Quantile clipping (default 1%/99%) |
| `neutralization.py` | OLS residualization on industry + log(cap) using `numpy.linalg.lstsq` |
| `real_train_evaluator.py` | Orchestrates the full pipeline; enforces `EvaluationContract` |

### Report Layer (`src/cogalpha/reports/`)

| Module | Purpose |
|--------|---------|
| `train_evaluation_report.py` | Markdown report with train-only disclaimers, top factors, errors, limitations |

### CLI (`src/cogalpha/cli/`)

| Module | Purpose |
|--------|---------|
| `evaluate_train.py` | `evaluate-train` command: loads candidates, evaluates on real or synthetic panel, generates report |

## Train-Only Contract

The `EvaluationContract` enforces:

- **Allowed prefixes**: `train_`
- **Forbidden fields**: `test_metrics`, `test_score`, `holdout_metrics`, `holdout_score`
- **Input isolation**: `FactorExecutor._strip_prohibited_columns()` removes `fwd_`, `test_`, `holdout_`, `future_return`, `target`, `label` columns before passing data to factor code
- **Forward return leakage prevention**: `drop_unavailable_forward_returns()` nullifies forward returns within `horizon` days of `train_end`

## Configuration

Example: `configs/real_train_evaluator.example.yaml`

```yaml
data:
  path: "data/ashare_daily.parquet"
  source: "akshare"
  adjust: "qfq"
  train_start: "2011-01-01"
  train_end: "2019-12-31"

evaluation:
  forward_horizon: 5
  min_cross_section_size: 30
  quantile_count: 5
  winsorize:
    enabled: true
    lower: 0.01
    upper: 0.99
  neutralization:
    enabled: false

output:
  root: "outputs/train_evaluation"

security:
  forbid_holdout_access: true
  forbid_test_metrics: true
```

## Usage

```bash
# Dry run (check config and candidates)
python -m cogalpha.cli.evaluate_train --dry-run --candidates sample_data/evolution/sample_candidates.json

# Evaluate on synthetic panel (CI/demo)
python -m cogalpha.cli.evaluate_train --synthetic --candidates sample_data/evolution/sample_candidates.json

# Evaluate on real panel data
python -m cogalpha.cli.evaluate_train --config configs/real_train_evaluator.example.yaml
```

## Test Coverage

Stage 4 adds **113 tests** across:

- `test_panel_schema.py` (12 tests)
- `test_returns.py` (8 tests)
- `test_factor_executor.py` (21 tests)
- `test_cross_sectional_metrics.py` (14 tests)
- `test_group_return.py` (5 tests)
- `test_turnover.py` (14 tests)
- `test_real_train_evaluator.py` (16 tests)
- `test_train_evaluation_report.py` (8 tests)
- `test_neutralization.py` (4 tests)
- `test_winsorize.py` (5 tests)
- `test_cli_evaluate_train.py` (6 tests)

**Total suite: 430 passed, 7 skipped**

## Security

- No hardcoded API keys (`sk-...`) anywhere in the codebase
- All API key references use environment variable placeholders (`${DEEPSEEK_API_KEY}`, etc.)
- `outputs/`, `data/`, `results/`, `logs/`, `cache/` are git-ignored
- Real data never committed; CI uses synthetic panels only

## Limitations

- Train metrics are **in-sample diagnostics only**; no OOS or holdout inference
- Neutralization uses lightweight OLS (no statsmodels dependency); for production, consider more sophisticated risk models
- Turnover is an estimate based on top-quantile intersection, not actual transaction costs
- Synthetic panel data does not capture real market microstructure effects

## Next Steps

- Stage 5: Holdout Auditor (separate, isolated evaluation on untouched test data)
- Stage 6: Live Paper Trading (real-time signal validation)
