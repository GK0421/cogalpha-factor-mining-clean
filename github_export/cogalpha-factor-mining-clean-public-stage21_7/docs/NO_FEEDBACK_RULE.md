# No Feedback Rule

## Definition

The **No Feedback Rule** states that holdout evaluation results must be completely isolated from the factor evolution loop. Holdout metrics are for **diagnostic observation only** and cannot influence any decision-making process that modifies, selects, ranks, or discards factors.

## Philosophy

Holdout evaluation is the "final exam" for the factor library. If you use the exam answers to study for the exam, the result is no longer valid. The same principle applies here: if holdout performance is used to tune the evolution process, the holdout is no longer an unbiased estimate.

## Forbidden Actions

The following actions are **strictly prohibited** after holdout evaluation:

### 1. Ranking
- Do not use `holdout_mean_ic` to re-rank factors
- Do not use `holdout_icir` to update `rank_score`
- Do not sort factors by holdout performance

### 2. Elite Pool
- Do not add/remove factors from elite pool based on holdout metrics
- Do not replace train-selected elites with holdout-selected elites

### 3. Parent Selection
- Do not select parents for crossover based on holdout performance
- Do not discard parents with poor holdout metrics

### 4. Mutation
- Do not mutate factors specifically to improve holdout metrics
- Do not use holdout feedback as a mutation signal

### 5. Crossover
- Do not preferentially combine factors with high holdout metrics
- Do not discard offspring with poor holdout metrics

### 6. Prompt Generation
- Do not include holdout metrics in LLM prompts for factor improvement
- Do not ask the LLM to "fix" factors with low holdout IC

### 7. Configuration Tuning
- Do not adjust `min_cross_section_size` based on holdout results
- Do not change `winsorize` bounds based on holdout metrics
- Do not modify `quantile_count` based on holdout group returns

## Allowed Actions

The following actions are **permitted** with holdout metrics:

### 1. Independent Diagnostic
- Generate a holdout report for research documentation
- Record holdout metrics in a separate audit trail
- Compute summary statistics for the report

### 2. Error Reporting
- Report factors that failed to execute on holdout data
- Document coverage issues or missing data

### 3. Descriptive Comparison
- Compare train IC vs holdout IC in the report (as descriptive, not prescriptive)
- Note decay in predictive power from train to holdout
- Discuss potential reasons for decay (regime change, overfitting, etc.)

## Contamination Examples

### Example 1: Direct Feedback (Severe)
```python
# FORBIDDEN: Using holdout metrics to update rank_score
for factor in library:
    factor.rank_score = holdout_result.holdout_mean_ic  # VIOLATION
```

### Example 2: Indirect Feedback (Severe)
```python
# FORBIDDEN: Using holdout metrics to filter elite pool
elites = [f for f in library if holdout_metrics[f.factor_id]["holdout_icir"] > 0.3]  # VIOLATION
```

### Example 3: Configuration Tuning (Severe)
```python
# FORBIDDEN: Adjusting config based on holdout results
if holdout_mean_ic < 0.01:
    config.min_cross_section_size = 10  # VIOLATION
```

### Example 4: Prompt Injection (Severe)
```python
# FORBIDDEN: Including holdout metrics in LLM prompt
prompt = f"Factor {f.factor_id} has holdout IC {holdout_ic}. Improve it."  # VIOLATION
```

### Example 5: Descriptive Comparison (Allowed)
```python
# ALLOWED: Reporting train vs holdout comparison in report
report.add_section(f"Train IC: {train_ic:.3f}, Holdout IC: {holdout_ic:.3f}")  # OK
```

## Audit Checklist

Before declaring holdout audit complete, verify:

- [ ] `HoldoutContract.no_feedback` is `True`
- [ ] Frozen library hash before == after
- [ ] No evolution checkpoint was written during holdout
- [ ] No elite pool update occurred during holdout
- [ ] No parent selection used holdout metrics
- [ ] No mutation/crossover used holdout metrics
- [ ] No LLM prompt included holdout metrics
- [ ] No `rank_score` was updated
- [ ] No `train_metrics` was modified
- [ ] Output path is under `outputs/holdout_audit/`
- [ ] All output metric keys start with `holdout_`
- [ ] Report contains no-feedback disclaimer
- [ ] ContaminationGuard passed with zero violations

## Enforcement

The `ContaminationGuard` in `src/cogalpha/holdout/contamination_guard.py` automatically checks:

1. Library hash unchanged
2. `no_feedback=True`
3. Output path under `outputs/holdout_audit/`
4. No forbidden keys in results
5. No evolution artifacts detected

Any violation triggers a `ContaminationGuardResult.passed=False` with detailed violations.

## References

- `src/cogalpha/holdout/contamination_guard.py`
- `src/cogalpha/holdout/holdout_audit.py`
- `docs/STAGE5_HOLDOUT_AUDIT.md`
- `docs/HOLDOUT_PROTOCOL.md`
