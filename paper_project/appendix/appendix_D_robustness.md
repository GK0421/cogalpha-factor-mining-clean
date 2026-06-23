# Appendix D: Robustness and Stress-Test Protocol

This appendix enumerates the planned robustness checks for the factor library. Each item includes the intended methodology and its current execution status. All items are **pending** because the real A-share data and the DeepSeek-generated factor library have not yet been produced. The framework is designed to be run automatically once the real factors are available.

## 1. Different Forward Horizons

- **Horizons**: 1-day, 5-day, 10-day, and 20-day forward returns.
- **Purpose**: Assess whether factor predictive power is concentrated at a specific horizon or generalizes across multiple horizons.
- **Method**: Recompute IC, IR, and Sharpe for each factor at each horizon using the same holdout period. Report the decay or stability of the metrics.
- **Current Status**: ⏳ Pending (`REAL_A_SHARE_DATA_PENDING`).

## 2. Different Winsorization Thresholds

- **Thresholds**: (0.01, 0.99) and (0.05, 0.95) quantile winsorization.
- **Purpose**: Test sensitivity to extreme outliers. A robust factor should not be entirely driven by a few extreme observations.
- **Method**: Apply winsorization at each threshold before neutralization and IC computation. Compare metric stability across thresholds.
- **Current Status**: ⏳ Pending (`REAL_A_SHARE_DATA_PENDING`).

## 3. Industry Neutralization

- **Purpose**: Remove industry-specific confounds so that factor performance reflects cross-sectional stock selection rather than sector bets.
- **Method**: Within each industry group (as defined by the CSRC or SW industry classification), subtract the industry mean from the factor score, then compute IC on the residual.
- **Requirement**: The input data must contain an `industry` or `industry_code` field.
- **Current Status**: ⏳ Pending (requires `industry` field in the A-share dataset; `REAL_A_SHARE_DATA_PENDING`).

## 4. Market-Cap Neutralization

- **Purpose**: Ensure that factors are not merely proxies for size (e.g., small-cap illiquidity premia).
- **Method**: Regress factor scores on log(market capitalization) within each cross-section, then compute IC on the residuals. Alternatively, bucket stocks by market-cap quintiles and report IC within each bucket.
- **Requirement**: The input data must contain a `market_cap` or `total_mv` field.
- **Current Status**: ⏳ Pending (requires `market_cap` field; `REAL_A_SHARE_DATA_PENDING`).

## 5. Excluding Extreme Market Periods

- **Periods to Exclude**: 2015 Q2–Q3 (A-share crash), 2020 Q1 (COVID-19 shock), and other identified extreme volatility regimes.
- **Purpose**: Distinguish between genuine cross-sectional predictive power and factor performance driven by market-wide stress or liquidity crises.
- **Method**: Recompute holdout metrics after masking out the extreme periods. Compare with full-sample results.
- **Current Status**: ⏳ Pending (`REAL_A_SHARE_DATA_PENDING`).

## 6. Subperiod Holdout Diagnostics

- **Subperiods**: 2020–2021, 2022–2023, 2024–2025.
- **Purpose**: Test whether the factor library is stable over time or if performance is concentrated in a single subperiod (a form of temporal overfitting).
- **Method**: For each subperiod, compute IC, IR, and Sharpe independently. Report the mean and standard deviation across subperiods. A large cross-subperiod variance indicates instability.
- **Current Status**: ⏳ Pending (`REAL_A_SHARE_DATA_PENDING`).

## 7. Transaction Cost Stress Test

- **Cost Assumptions**: 10 bps, 20 bps, and 50 bps per side (round-trip: 20 bps, 40 bps, 100 bps).
- **Purpose**: Assess whether the factor's predictive power survives realistic trading costs. Many factors with high turnover become unprofitable after costs.
- **Method**: Adjust the Sharpe ratio and IR by subtracting the estimated cost drag (turnover × round-trip cost). Report the net metrics and the fraction of factors that remain viable at each cost level.
- **Current Status**: ⏳ Pending (`REAL_A_SHARE_DATA_PENDING`).

## 8. Multiple Testing Adjustment

- **Method**: Benjamini-Hochberg (BH) False Discovery Rate (FDR) control at 5% and 10% levels.
- **Purpose**: Because the LLM generates many candidate factors, some will appear significant by chance. Adjusting for multiple testing provides a more honest estimate of the true discovery rate.
- **Method**: Collect all holdout p-values (or IC-based significance metrics), rank them, and apply the BH procedure. Report the number of factors that survive the FDR threshold.
- **Current Status**: ⏳ Pending (`REAL_A_SHARE_DATA_PENDING`).

## 9. Probability of Backtest Overfitting (PBO) / Deflated Sharpe Ratio

- **Purpose**: Estimate the probability that the selected factors' performance is due to overfitting rather than true predictive power. The Deflated Sharpe Ratio (DSR) proposed by Bailey and López de Prado (2014) adjusts the Sharpe ratio for the number of trials, the variance of the Sharpe ratios, and the skewness and kurtosis of the returns.
- **Method**: Compute the PBO using the CSCV (Combinatorially Symmetric Cross-Validation) algorithm or the DSR using the estimated number of independent trials.
- **Current Status**: ⏳ Pending. This is acknowledged as a **limitation** of the current protocol draft. The full PBO/DSR computation requires a large number of independent factor paths and significant computational resources. We plan to address this in the empirical validation stage.
- **Note**: This is listed as a limitation rather than a completed test. Any claims of factor validity will be conditional on the results of this test.

## Summary Table

| Robustness Check | Methodology | Data Requirement | Status |
|------------------|-------------|------------------|--------|
| Forward Horizons | Recompute at 1/5/10/20 days | A-share OHLCV | ⏳ Pending |
| Winsorization | 0.01/0.99 and 0.05/0.95 | A-share OHLCV | ⏳ Pending |
| Industry Neutralization | Industry-mean residual | `industry` field | ⏳ Pending |
| Market-Cap Neutralization | Size residual or bucket IC | `market_cap` field | ⏳ Pending |
| Exclude Extreme Periods | Mask 2015 crash, 2020 COVID | A-share OHLCV | ⏳ Pending |
| Subperiod Holdout | 2020-21, 2022-23, 2024-25 | A-share OHLCV | ⏳ Pending |
| Transaction Cost Stress | 10/20/50 bps per side | Factor + turnover | ⏳ Pending |
| Multiple Testing (BH FDR) | FDR at 5% and 10% | Holdout p-values | ⏳ Pending |
| PBO / Deflated Sharpe | CSCV or DSR | Large trial count | ⏳ Pending (Limitation) |

**Label**: `PLACEHOLDER_RESULT` — All robustness checks are protocol-only. Empirical execution requires the real A-share dataset and the DeepSeek-generated factor library. `REAL_A_SHARE_DATA_PENDING` / `REAL_DEEPSEEK_RUN_PENDING`.
