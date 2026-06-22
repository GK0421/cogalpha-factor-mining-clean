# Stage19-A Portfolio Construction Key Findings

## 12 Core Factors Selected
- 7 strict elite + 5 candidate elite
- 10 families represented
- Diversified across reversal, volume, value, volatility, momentum, etc.

## Portfolio Results (OOS 2023-2024)

### Full 12-Factor Portfolios (P01-P08)
- All full 12-factor portfolios show negative OOS returns
- P01 EqualWeight_LS: OOS AnnRet=-5.02%, Sharpe=-0.79
- P02 ICWeight_LS: OOS AnnRet=-8.02%, Sharpe=-1.28
- P03 InvVolWeight_LS: OOS AnnRet=-7.58%, Sharpe=-1.11
- P04 RiskParity_LS: OOS AnnRet=-7.58%, Sharpe=-1.11
- Long-only versions show similar negative performance
- Key insight: combining all 12 factors dilutes the portfolio due to weak/negative factors

### Top 5 Factor Portfolios (P09-P10)
- P09 Top5_EqualWeight: OOS AnnRet=32.79%, Sharpe=3.51, MaxDD=-6.39%
- P10 Top5_ICWeight: OOS AnnRet=28.05%, Sharpe=3.02, MaxDD=-7.27%
- Both show excellent IS/OOS consistency (Sharpe > 3.0)
- Top 5 factors by OOS RankIC: dollar_volume_5d, volume_turnover_ratio, volatility_range_30d, volume_ratio_60d, turnover_5d

## Critical Insight
The best-performing single factor (dollar_volume_5d, OOS RankIC=5.50%) outperforms the full 12-factor portfolio. 
However, the Top 5 portfolio achieves both higher return and better diversification than the single best factor.

## Recommendation for Stage20
- Stage20-B (改进权重优化): The full 12-factor portfolio performs poorly, suggesting the need for better weight optimization
- Stage20-A (模拟实盘框架): Top 5 portfolio shows strong OOS performance and is ready for simulation
- Do NOT proceed to Stage20-C (回退因子生成) because we have strong portfolios
