# Evolution Engine

The CogAlpha evolution engine performs train-only factor evolution through an iterative process of evaluation, ranking, elite selection, parent selection, and offspring generation.

## Flow

```
initial candidates
→ train-only evaluation
→ ranking (train metrics only)
→ elite pool update
→ parent selection
→ offspring generation (mutation + crossover)
→ next generation candidates
→ repeat N generations
→ checkpoint / audit / export
```

## Train-Only Contract

**The engine NEVER uses test metrics for any decision.**

Forbidden during evolution:
- `test_metrics`
- `test_score`
- `holdout_metrics`
- `holdout_score`

Allowed:
- `train_metrics` (e.g., `train_ic`, `train_rank_ic`, `train_ir`)
- `rank_score` (computed from train metrics)
- `evaluation_status`, `evaluation_error`, `evaluation_diagnostics`

If candidates contain `test_metrics`, they are sanitized (cleared) before any processing.

## Components

- `GenerationRunner`: orchestrates N generations
- `EvolutionLoop`: single generation pipeline
- `FactorRanker`: train-only composite scoring
- `ElitePool`: cross-generation elite retention
- `ParentSelector`: seed-reproducible selection
- `MutationOperator` / `CrossoverOperator`: offspring generation
- `OffspringValidator`: safety checks
- `MockTrainEvaluator`: deterministic mock evaluation
- `CheckpointManager`: save/resume
- `AuditExporter`: export CSV/JSONL

## Seed Reproducibility

Set `seed` and `evaluation_seed` in `GenerationConfig` for fully deterministic runs.

## Holdout Audit

Test metrics are **only** used in a separate, independent holdout audit phase *after* evolution completes. They never enter the loop.
