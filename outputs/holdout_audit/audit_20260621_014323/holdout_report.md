# Holdout Audit Report

**Audit Run ID**: audit_20260621_014323
**Git Commit**: 
**Factor Library Hash**: 9271d75f1116e1efc2806afa86b2f44b
**Data Source**: synthetic

## Periods
- **Train**: 2011-01-01 to 2019-12-31
- **Holdout**: 2020-01-01 to 2025-12-31

## Factor Summary
- Total factors: 4
- Valid factors: 0
- Invalid factors: 4

## Evaluation Settings
- Forward horizon: 5 days
- Min cross-section size: 30
- Quantile count: 5
- Winsorization: True
- Neutralization: False

## Holdout Diagnostic Table

| Factor | Mean IC | ICIR | Long-Short | Coverage | Turnover |
|--------|---------|------|------------|----------|----------|

## Factor Errors
- **exp_13641a01**: Factor execution failed
- **exp_fd960940**: Factor execution failed
- **exp_097ea3a0**: Factor execution failed
- **exp_7fc0bd41**: Factor execution failed

## Contamination Guard Result
- **Passed**: True
- **No Feedback Confirmed**: True
- **Library Hash Before**: 9271d75f1116e1efc2806afa86b2f44b
- **Library Hash After**: 9271d75f1116e1efc2806afa86b2f44b

No contamination violations detected.

## Limitations
- Synthetic data used for demo
- Holdout metrics are diagnostic only

## Disclaimer

> **Holdout audit is diagnostic only.**
> **Holdout results must not be used to tune, select, mutate, rank, or discard factors.**
> **No feedback from holdout audit is allowed into the evolution loop.**
> **This report is not investment advice.**
> **Independent replication is required before any research claim.**
