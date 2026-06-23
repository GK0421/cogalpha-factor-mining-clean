# Holdout Audit Report

**Audit Run ID**: audit_20260621_010917
**Git Commit**: 
**Factor Library Hash**: e6375e79d41edda817bb29b4071f9dd2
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
- **exp_b1f05318**: Factor execution failed
- **exp_6b88dae5**: Factor execution failed
- **exp_0ab336cf**: Factor execution failed
- **exp_4e11cdb9**: Factor execution failed

## Contamination Guard Result
- **Passed**: True
- **No Feedback Confirmed**: True
- **Library Hash Before**: e6375e79d41edda817bb29b4071f9dd2
- **Library Hash After**: e6375e79d41edda817bb29b4071f9dd2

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
