# Experiment Lineage

**Report Run ID**: monkey_test

## Summary
- Total stages documented: 5

## Stages

### Data Ingestion (monkey_test_data)

- **Timestamp**: 2026-06-20T01:39:12.091156+00:00
- **Git Commit**: N/A
- **Decision Use**: training_and_evaluation

**Input Artifacts**:
- synthetic

**Output Artifacts**:
- cleaned_panel.parquet

**Allowed Downstream**:
- train_evaluator
- evolution_loop

**Forbidden Downstream**:
- holdout_evaluator

### Factor Evolution (monkey_test_evolution)

- **Timestamp**: 2026-06-20T01:39:12.091156+00:00
- **Git Commit**: N/A
- **Decision Use**: train_only

**Input Artifacts**:
- cleaned_panel.parquet
- prompt_templates

**Output Artifacts**:
- elite_factors.json
- generation_logs

**Allowed Downstream**:
- train_evaluator

**Forbidden Downstream**:
- holdout_evaluator

### Train Evaluation (monkey_test_train_eval)

- **Timestamp**: 2026-06-20T01:39:12.091156+00:00
- **Git Commit**: N/A
- **Decision Use**: train_only

**Input Artifacts**:
- elite_factors.json
- cleaned_panel.parquet

**Output Artifacts**:
- train_metrics.csv
- train_evaluation_report.md

**Allowed Downstream**:
- elite_pool_update

**Forbidden Downstream**:
- holdout_evaluator

### Holdout Audit (monkey_test_holdout)

- **Timestamp**: 2026-06-20T01:39:12.091156+00:00
- **Git Commit**: N/A
- **Decision Use**: diagnostic_only

**Input Artifacts**:
- frozen_factor_library.json
- holdout_panel.parquet

**Output Artifacts**:
- holdout_metrics.csv
- holdout_report.md
- contamination_guard_report.md

**Allowed Downstream**:
- paper_reporting

**Forbidden Downstream**:
- evolution_loop
- elite_pool_update
- parent_selection
- mutation
- crossover

### Paper Reporting (monkey_test)

- **Timestamp**: 2026-06-20T01:39:12.091156+00:00
- **Git Commit**: N/A
- **Decision Use**: documentation_only

**Input Artifacts**:
- holdout_metrics.csv
- train_metrics.csv
- frozen_factor_library.json

**Output Artifacts**:
- N/A

**Allowed Downstream**:
- publication
- archive

**Forbidden Downstream**:
- evolution_loop
- elite_pool_update
- train_evaluator


---

> **Note**: This lineage table documents the provenance of all artifacts. It does not imply causality or performance guarantees.
