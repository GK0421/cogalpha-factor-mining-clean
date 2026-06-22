# Stage18 Public Summary Report

## 1. Overview
Stage18 completed a full out-of-sample (OOS) validation pipeline for 107 alpha factors on China A-shares.

## 2. Data Requirements
- **Market**: China A-shares
- **Period**: 2020-01-01 to 2024-12-31 (1,207 trading days, 5,563 stocks)
- **Frequency**: Daily
- **Required columns**: symbol, trade_date, open, high, low, close, pre_close, pct_chg, vol, amount, basic_turnover_rate, basic_pe, basic_pb, basic_total_mv, basic_circ_mv

## 3. Sample Splits
- **IS**: 2020-01-01 to 2022-12-31 (3 years)
- **OOS**: 2023-01-01 to 2024-12-31 (2 years)
- **Full**: 2020-01-01 to 2024-12-31 (5 years)

## 4. Factor Counts
- **Total**: 107
- **Successful**: 105
- **Failed**: 2 (fac_s17_125, fac_s17_121 - symbol reference error)
- **Strict Elite**: 7
- **Candidate Elite**: 30
- **Rejected**: 70
- **Anomaly**: 1 (fac_s17_141)

## 5. Strict Elite Factors
| Factor | Name | OOS RankIC | OOS Sharpe |
|--------|------|------------|------------|
| fac_s17_024 | reversal_max_2d | 1.62% | 1.96 |
| fac_s17_049 | dollar_volume_5d | 5.50% | 3.04 |
| fac_s17_059 | volume_ratio_60d | 5.30% | 2.62 |
| fac_s17_081 | pe_trend_10d | 3.18% | 1.18 |
| fac_s17_091 | volatility_skew_20d | 2.72% | 1.46 |
| fac_s17_130 | volume_price_correlation_10d | 4.43% | 1.84 |
| fac_s17_136 | volume_weighted_price_momentum_20d | 2.43% | 1.79 |

## 6. OOS Strongest Factor
**fac_s17_049 / dollar_volume_5d** - OOS RankIC: 5.50%, Sharpe: 3.04

## 7. fac_s17_141 Anomaly Diagnosis
- **Factor**: short_term_reversal
- **Issue**: RankIC positive but Pearson IC negative, Sharpe negative
- **Diagnosis**: NOT a bug. The sample period exhibited short-term momentum rather than reversal.
- **Conclusion**: Valid factor but market regime contradicted hypothesis. Labeled "anomaly" and rejected.

## 8. Methodology
- Direction correction based on IS RankIC sign
- Low-memory pure NumPy evaluation with chunked processing
- Composite score combining OOS RankIC, Sharpe, stability, monotonicity, coverage, turnover
- Family deduplication to prevent over-concentration

## 9. Stage19 Recommendation
**Stage19-A: Portfolio Construction**
- Must start with correlation matrix and VIF/clustering
- Build equal-weight, ICIR-weighted, Sharpe-weighted, low-turnover portfolios
- OOS backtest on 2023-2024
- Evaluate portfolio returns, drawdown, turnover, IC

## 10. Data Disclaimer
Original market data is NOT included. Users must obtain their own data from licensed providers.

## 11. Research Disclaimer
This is a research project for educational purposes only. It does NOT constitute investment advice.
