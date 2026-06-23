# Methodology Report

## Data Pipeline
- Load OHLCV panel data (synthetic or real via AKShare).
- Compute forward returns with configurable horizon.
- Validate schema with PanelSchemaValidator.
- Winsorize at configurable percentiles.
- Apply neutralization if enabled.

## Factor Generation
- LLM abstraction layer generates candidate factor expressions.
- Multiple agents with distinct generation modes (mild, moderate, creative, divergent, concrete).
- Temperature range per mode controls exploration-exploitation trade-off.
- Population initialized with fixed size; evolved via mutation and crossover.

## Quality Control
- Syntax validation via sandboxed execution.
- Leakage detection via static code analysis.
- Quality checker evaluates factor coverage, missing rate, and monotonicity.
- Invalid or leaked factors are rejected before evaluation.

## Evaluation Protocol
- Train-evaluator computes cross-sectional metrics on in-sample data.
- Metrics include IC, Rank IC, ICIR, Rank ICIR, long-short return, turnover.
- Elite pool is updated based on train metrics only.
- No holdout data is used during training or evolution.

## Holdout Protocol
- Frozen factor library is sealed before holdout audit.
- HoldoutContract enforces train/holdout separation and no_feedback=True.
- HoldoutEvaluator computes diagnostic metrics with 'holdout_' prefix.
- ContaminationGuard verifies library hash and absence of feedback.

## Reporting Protocol
- All reports are generated from existing artifacts only.
- Reports do not modify evolution, evaluation, or holdout logic.
- Holdout metrics are documented as diagnostic only.
- Mandatory disclaimers are included in every report section.

## Limitations
- Synthetic data does not capture real market microstructure.
- Transaction costs, slippage, and market impact are not modeled.
- Single holdout period may not generalize across regimes.
- LLM-generated factors may lack economic interpretability.
- No statistical tests for multiple comparison or selection bias.

> **Disclaimer**: This methodology report documents the process as implemented. It does not validate the process, guarantee results, or imply outperformance. This is not investment advice.
