# Train Evaluation Method

## Philosophy

The CogAlpha factor mining framework follows a **strict train-eval-holdout separation**:

1. **Train**: In-sample factor discovery, evolution, and ranking
2. **Eval**: Cross-validation on train data (diagnostics only, no selection)
3. **Holdout**: Completely untouched until final audit; never used for model selection

This document describes the **Train Evaluation** phase—the metrics, methods, and interpretations used during factor evolution.

## Metric Definitions

### Cross-Sectional Metrics

| Metric | Formula | Interpretation |
|--------|---------|----------------|
| **IC** (Information Coefficient) | `corr(factor_t, return_t+1)` | Pearson correlation between factor and next-period return. Daily cross-sectional average. |
| **RankIC** | `corr(rank(factor_t), rank(return_t+1))` | Spearman correlation; more robust to outliers. |
| **ICIR** | `mean(IC) / std(IC)` | Risk-adjusted predictive power; higher = more stable. |
| **RankICIR** | `mean(RankIC) / std(RankIC)` | Risk-adjusted rank predictive power. |
| **Positive IC Ratio** | `fraction of days with IC > 0` | Directional consistency. |
| **t-stat** | `mean(IC) / (std(IC) / sqrt(n_days))` | Statistical significance of mean IC. |

### Group Return Metrics

| Metric | Formula | Interpretation |
|--------|---------|----------------|
| **Group Return Mean** | `mean(return)` per quantile | Monotonicity check: higher quantiles should have higher returns. |
| **Long-Short Mean** | `mean(Q_top - Q_bottom)` | Daily top-minus-bottom spread; raw alpha estimate. |
| **Long-Short t-stat** | `mean(LS) / (std(LS) / sqrt(n_days))` | Significance of spread. |
| **Monotonicity Score** | `corr(quantile_rank, group_mean_return)` | Perfect monotonicity = 1.0. |

### Coverage & Quality Metrics

| Metric | Formula | Interpretation |
|--------|---------|----------------|
| **Coverage** | `valid_obs / total_obs` | Fraction of date-symbol pairs with non-null factor. |
| **Missing Rate** | `missing_obs / total_obs` | Complement of coverage. |
| **Turnover** | `1 - intersection(prev_top, curr_top) / len(prev_top)` | Portfolio churn estimate; lower = cheaper to trade. |
| **Factor Std** | `mean(daily_cross_sectional_std)` | Dispersion of factor values. |
| **Factor Unique Ratio** | `nunique / valid_obs` | Low values suggest discrete or clustered factor. |

## Forward Returns

Forward returns are computed as:

```
fwd_return_h = (close_{t+h} / close_t) - 1
```

**Important:** Forward returns are **labels only**. They are:
- Computed by the evaluator after schema validation
- Never passed to factor code as input (`FactorExecutor._strip_prohibited_columns` removes them)
- Dropped (set to NA) within `horizon` days of `train_end` to prevent leakage

## Winsorization

Default: clip at 1st and 99th percentiles.

Purpose: Reduce the influence of extreme factor values on IC and group return computations without removing observations.

## Neutralization (Optional)

Residualizes factor against:
- Industry dummies (one-hot encoded)
- Log(market capitalization)

Implementation: `numpy.linalg.lstsq` (no statsmodels dependency).

**When to use:** If you want factor purity independent of known risk exposures. Default is **disabled** because:
- Industry and market cap data may not always be available
- Adds computational overhead
- May obscure genuine style factors

## Interpretation Guidelines

### Good Factor
- `mean_ic > 0.02` (daily)
- `icir > 0.3`
- `positive_ic_ratio > 0.55`
- `monotonicity_score > 0.5`
- `long_short_mean > 0` with `t_stat > 2`
- `coverage > 0.9`
- `turnover < 0.5` (monthly rebalancing)

### Warning Signs
- `mean_ic` very high (>0.15) → possible lookahead or data leakage
- `turnover > 0.8` → expensive to implement; may be noise
- `coverage < 0.5` → factor is sparse or conditional
- `factor_unique_ratio < 0.01` → factor is essentially discrete (e.g., binary)

### Common Pitfalls
1. **Survivorship bias**: Panel must include delisted/suspended stocks
2. **Lookahead bias**: Forward returns computed from future prices; never use future prices in factor code
3. **Selection bias**: If factor requires data not available at time t (e.g., earnings announced after market close), it's a lookahead
4. **Overfitting**: High IC on train with no theoretical basis

## Synthetic Data for CI

Tests use synthetic panels with known properties:
- `make_panel_with_known_factor()` creates momentum-like data where `pct_change(close)` positively predicts future returns
- A momentum factor (`groupby('symbol')['close'].pct_change()`) should show positive IC on this data
- This provides a sanity check that the evaluator correctly identifies predictive signals

## References

- `src/cogalpha/evaluation/cross_sectional_metrics.py`
- `src/cogalpha/evaluation/group_return.py`
- `src/cogalpha/evaluation/turnover.py`
- `src/cogalpha/evaluation/real_train_evaluator.py`
- `tests/test_cross_sectional_metrics.py`
- `tests/test_group_return.py`
- `tests/test_real_train_evaluator.py`
