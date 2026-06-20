# Stage 5: Holdout Audit

## Overview

Stage 5 implements the **independent holdout audit**—a strict, no-feedback evaluation of the frozen factor library on data that was never seen during training or evolution. Holdout metrics are diagnostic only; they cannot flow back into the evolution loop, ranking, selection, mutation, or crossover.

## Architecture

```
HoldoutContract (train_end < holdout_start, no_feedback=True)
         ↓
FrozenFactorLibrary (immutable, hash-verified)
         ↓
HoldoutEvaluator (evaluates only on holdout period)
         ↓
HoldoutMetrics (all keys prefixed with holdout_)
         ↓
ContaminationGuard (verifies no feedback to evolution)
         ↓
HoldoutAudit (exports artifacts, generates report)
         ↓
HoldoutReport (markdown with mandatory disclaimers)
```

## Modules

### Holdout Core (`src/cogalpha/holdout/`)

| Module | Purpose |
|--------|---------|
| `holdout_contract.py` | Immutable contract defining train/holdout boundary |
| `frozen_factor_library.py` | Immutable factor library with deterministic hash |
| `holdout_metrics.py` | Computes holdout metrics (all `holdout_` prefix) |
| `holdout_evaluator.py` | Evaluates frozen library on holdout period only |
| `contamination_guard.py` | Guards against holdout → evolution feedback |
| `holdout_audit.py` | End-to-end orchestrator; exports all artifacts |

### Report (`src/cogalpha/reports/`)

| Module | Purpose |
|--------|---------|
| `holdout_report.py` | Markdown report with no-feedback disclaimers |

### CLI (`src/cogalpha/cli/`)

| Module | Purpose |
|--------|---------|
| `holdout.py` | `holdout-audit` CLI command |

## Key Principles

### 1. Train-Holdout Separation

- `holdout_start` must be strictly after `train_end`
- No overlap between train and holdout periods
- Contract is immutable (`frozen=True` dataclass)

### 2. No Feedback Rule

Holdout metrics are **diagnostic only**. They must never:
- Influence factor ranking
- Update elite pool
- Guide parent selection
- Drive mutation or crossover
- Tune configuration parameters
- Be written back to `train_metrics`, `test_metrics`, or `rank_score`

### 3. Frozen Factor Library

- Loaded once before audit
- Hash is computed deterministically from canonical JSON
- Cannot be modified during audit (`__setattr__` guards)
- Hash before and after must match (verified by ContaminationGuard)

### 4. Contamination Guard

Checks for:
- Library hash change
- `no_feedback=False`
- Forbidden keys in output (`train_`, `test_`, `rank_score`, etc.)
- Evolution checkpoint writes
- Elite pool / parent selection writes
- Output path outside `outputs/holdout_audit/`

## Output Artifacts

All written to `outputs/holdout_audit/<run_id>/`:

| File | Description |
|------|-------------|
| `holdout_contract.json` | Serialized contract |
| `frozen_factor_library_manifest.json` | Library hash and metadata |
| `holdout_metrics.csv` | Per-factor holdout metrics |
| `holdout_factor_errors.jsonl` | Errors per factor |
| `holdout_audit_trail.jsonl` | Full audit trail |
| `contamination_guard_report.md` | Guard pass/fail report |
| `holdout_report.md` | Final diagnostic report |
| `method_config.json` | Evaluation configuration |

All files are git-ignored by default.

## CLI Usage

```bash
# Dry run (check contract + library only)
python -m cogalpha.cli.holdout --factor-library sample_data/evolution/sample_candidates.json --dry-run

# Full synthetic audit
python -m cogalpha.cli.holdout --factor-library sample_data/evolution/sample_candidates.json --synthetic

# Real data audit (requires data/ashare_daily.parquet)
python -m cogalpha.cli.holdout --config configs/holdout_audit.example.yaml
```

## Configuration

Example: `configs/holdout_audit.example.yaml`

```yaml
data:
  holdout_start: "2020-01-01"
  holdout_end: "2020-12-31"

contract:
  train_start: "2011-01-01"
  train_end: "2019-12-31"
  holdout_start: "2020-01-01"
  holdout_end: "2020-12-31"
  factor_library_hash: ""
  no_feedback: true

audit:
  forward_horizon: 5
  min_cross_section_size: 30
  quantile_count: 5
  winsorize:
    enabled: true
    lower: 0.01
    upper: 0.99
  neutralization:
    enabled: false

security:
  no_feedback: true
  forbid_llm: true
  forbid_evolution_writeback: true
  forbid_rank_update: true

output:
  root: "outputs/holdout_audit"
```

## Test Coverage

Stage 5 adds **67 tests** across:

- `test_holdout_contract.py` (12 tests)
- `test_frozen_factor_library.py` (14 tests)
- `test_holdout_metrics.py` (14 tests)
- `test_holdout_evaluator_synthetic.py` (17 tests)
- `test_holdout_contamination_guard.py` (11 tests)
- `test_holdout_report_no_secret.py` (8 tests)
- `test_holdout_cli_synthetic.py` (7 tests)
- `test_holdout_no_feedback_end_to_end.py` (10 tests)

**Total suite: 523 passed, 7 skipped**

## Security

- No hardcoded API keys
- No `.env` or `config.yaml` committed
- No real data committed
- `outputs/`, `data/`, `results/`, `logs/`, `cache/` are git-ignored
- Holdout audit does not read `DEEPSEEK_API_KEY`
- Holdout audit does not import LLM providers
- Holdout audit does not write evolution artifacts

## Limitations

- Holdout metrics are **out-of-sample diagnostics only**
- No OOS inference should be used for factor selection
- Single holdout period may not capture regime changes
- Transaction costs and market impact are not modeled
- Synthetic data does not capture real market microstructure

## References

- `docs/NO_FEEDBACK_RULE.md`
- `docs/TRAIN_EVALUATION_METHOD.md`
- `docs/DATA_CLEANING_AUDIT.md`
- `docs/HOLDOUT_PROTOCOL.md`
