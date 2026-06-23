# Appendix: No-Feedback Rule

- **No Feedback Enabled**: True
- **Contract Class**: cogalpha.holdout.holdout_contract.HoldoutContract
- **Guard Class**: cogalpha.holdout.contamination_guard.ContaminationGuard

## Forbidden Actions
- Using holdout metrics to update factor rank_score.
- Using holdout metrics to select parents for mutation or crossover.
- Using holdout metrics to tune evolution hyperparameters.
- Writing holdout metrics back to train_metrics or test_metrics.
- Modifying the frozen factor library during or after holdout audit.
- Using holdout diagnostics to discard or promote factors in the elite pool.

## Enforcement Mechanisms
- Immutable HoldoutContract with no_feedback=True.
- ContaminationGuard checks library hash before and after audit.
- FrozenFactorLibrary blocks mutation via __setattr__ guards.
- Holdout metric keys are prefixed with 'holdout_' and forbidden in evolution.
- Audit trail is written to immutable log files.

> **Disclaimer**: The no-feedback rule is a research integrity control. It does not imply that holdout metrics are unbiased or that the model is validated. This is not investment advice.
