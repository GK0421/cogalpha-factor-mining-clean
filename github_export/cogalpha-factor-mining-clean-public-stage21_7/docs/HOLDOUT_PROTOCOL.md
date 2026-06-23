# Holdout Protocol

## Purpose

The Holdout Protocol enforces strict separation between **training** and **holdout evaluation**. Holdout data is never used during factor discovery, evolution, or selection. It is only evaluated after the factor library is frozen.

## Principles

1. **Train-Holdout Gap**: Holdout period must start strictly after train period ends. No overlap is allowed.
2. **Frozen Library**: The factor library is loaded once and hashed deterministically. It cannot be modified during audit.
3. **No Feedback**: Holdout results are **never** written back to evolution loop, ranking, elite pool, parent selector, mutation, or crossover.
4. **Independent Audit**: Holdout evaluation is a separate, standalone process with its own report.

## HoldoutContract

The `HoldoutContract` defines the audit boundary:

| Field | Description |
|-------|-------------|
| `train_start` | Training period start (inclusive) |
| `train_end` | Training period end (inclusive) |
| `holdout_start` | Holdout period start (inclusive); must be > train_end |
| `holdout_end` | Holdout period end (inclusive) |
| `factor_library_hash` | SHA-256 hash of the frozen factor library |
| `audit_run_id` | Unique identifier for this audit |
| `no_feedback` | Default True; prevents holdout results from flowing back |

### Validation Rules

- `train_end < holdout_start` (strictly)
- `train_start <= train_end`
- `holdout_start <= holdout_end`
- `factor_library_hash` is non-empty
- `no_feedback` is True by default

## FrozenFactorLibrary

The `FrozenFactorLibrary` is loaded from a JSON or JSONL file before the audit begins.

### Properties

- `frozen=True` after loading
- `library_hash` computed deterministically from canonical JSON of all factors
- Factors cannot be added, removed, or modified after loading
- Sensitive fields (`raw_code`, `train_metrics`, `rank_score`, `generation`, `parent_ids`) are guarded

### Usage

```python
from cogalpha.holdout.frozen_factor_library import FrozenFactorLibrary
from cogalpha.holdout.holdout_contract import HoldoutContract

lib = FrozenFactorLibrary.from_json("outputs/factor_library.json")
contract = HoldoutContract(
    train_start="2011-01-01",
    train_end="2019-12-31",
    holdout_start="2020-01-01",
    holdout_end="2020-12-31",
    factor_library_hash=lib.library_hash,
)
assert contract.no_feedback is True
```

## Contamination Prevention

The following must **never** happen:

1. Reading `holdout_metrics` during evolution loop iteration
2. Using `holdout_score` in `FactorRanker` or `ElitePool`
3. Selecting parents based on holdout performance
4. Mutating or crossing over factors based on holdout results
5. Writing holdout results back to `train_metrics`, `rank_score`, or `status`

## Audit Flow

```
Freeze Factor Library → Compute Hash
            ↓
Validate HoldoutContract
            ↓
Load Holdout Panel Data (unseen during training)
            ↓
Evaluate Each Factor on Holdout Data
            ↓
Generate Independent Holdout Report
```

## Configuration

See `configs/holdout_audit.example.yaml` for example configuration.

## References

- `src/cogalpha/holdout/holdout_contract.py`
- `src/cogalpha/holdout/frozen_factor_library.py`
- `docs/TRAIN_EVALUATION_METHOD.md`
- `docs/DATA_CLEANING_AUDIT.md`
