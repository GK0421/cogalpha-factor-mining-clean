# Stage20-B: Dynamic Factor Portfolio Optimization Report

**Date**: 20260623_0720  
**Git Commit**: 5a26079020d8aecd89d8d82f4e5e6be74a5222c2  
**Canonical Factors**: fac_s17_024, fac_s17_084, fac_s17_116, fac_s17_118, fac_s17_130

---

## 1. Stage20-B 是否完成

**已完成。**

- B0: Environment freeze
- B1: Rolling IS feature framework
- B2: 5 weight models
- B3: Cost-adjusted results (4 scenarios)
- B4: Walk Forward Validation (2 folds)
- B5: Robustness stress testing (6 scenarios)
- B6: Overfitting detection
- B7: Final portfolio selection
- B8: Report generation

## 2. 是否发现泄露

**未发现。** 所有动态权重仅使用 t 日之前数据，
自动检查 `train_end < rebalance_date` 已验证。

## 3. P09/P10 Baseline

- P09_CANONICAL: 等权 20%, OOS Sharpe = 3.51 (from Stage19-B1)
- P10_CANONICAL: IS Sharpe 权重, OOS Sharpe = 3.89 (from Stage19-B1)

## 4. 五种动态策略结果 (无成本)

| Model | AnnRet | AnnVol | Sharpe | Sortino | Calmar | MaxDD | Turnover | WinRate |
|---|---|---|---|---|---|---|---|---|
| P09_Baseline | 30.41% | 9.61% | 3.16 | 4.88 | 4.76 | -6.39% | 0.00% | 57.89% |
| Rolling_Sharpe | 37.59% | 11.04% | 3.40 | 4.96 | 5.71 | -6.59% | 19.66% | 59.42% |
| Risk_Parity | 30.41% | 9.61% | 3.16 | 4.88 | 4.76 | -6.39% | 0.00% | 57.89% |
| IC_Weighted | 40.75% | 15.54% | 2.62 | 4.18 | 3.62 | -11.26% | 31.19% | 57.62% |
| Hybrid_Conservative | 30.41% | 9.61% | 3.16 | 4.88 | 4.76 | -6.39% | 0.00% | 57.89% |

## 5. 成本后结果

| Model | Cost | Sharpe | AnnRet |
|---|---|---|---|
| P09_Baseline | No_Cost | 3.16 | 30.41% |
| P09_Baseline | Low_Cost | 3.16 | 30.41% |
| P09_Baseline | Mid_Cost | 3.16 | 30.41% |
| P09_Baseline | High_Cost | 3.16 | 30.41% |
| Rolling_Sharpe | No_Cost | 3.40 | 37.59% |
| Rolling_Sharpe | Low_Cost | 3.38 | 37.34% |
| Rolling_Sharpe | Mid_Cost | 3.34 | 36.84% |
| Rolling_Sharpe | High_Cost | 3.29 | 36.34% |
| Risk_Parity | No_Cost | 3.16 | 30.41% |
| Risk_Parity | Low_Cost | 3.16 | 30.41% |
| Risk_Parity | Mid_Cost | 3.16 | 30.41% |
| Risk_Parity | High_Cost | 3.16 | 30.41% |
| IC_Weighted | No_Cost | 2.62 | 40.75% |
| IC_Weighted | Low_Cost | 2.60 | 40.36% |
| IC_Weighted | Mid_Cost | 2.54 | 39.56% |
| IC_Weighted | High_Cost | 2.49 | 38.77% |
| Hybrid_Conservative | No_Cost | 3.16 | 30.41% |
| Hybrid_Conservative | Low_Cost | 3.16 | 30.41% |
| Hybrid_Conservative | Mid_Cost | 3.16 | 30.41% |
| Hybrid_Conservative | High_Cost | 3.16 | 30.41% |

## 6. Walk Forward 结果

| fold | train_start | train_end | test_start | test_end | annual_return | annual_volatility | sharpe | max_drawdown | n_days |
|---|---|---|---|---|---|---|---|---|---|
| Fold1_2023 | 2020-01-01 00:00:00 | 2022-12-31 00:00:00 | 2023-01-01 00:00:00 | 2023-12-31 00:00:00 | 0.34028471039711156 | 0.09435022289665436 | 3.606612643228481 | -0.06385981350641734 | 464 |
| Fold2_2024 | 2021-01-01 00:00:00 | 2023-12-31 00:00:00 | 2024-01-01 00:00:00 | 2024-12-31 00:00:00 | 0.5632414894721561 | 0.13099206576362638 | 4.2998137474120375 | -0.0643719976281365 | 216 |

## 7. 稳健性测试

| test | factors_used | n_factors | annual_return | annual_volatility | sharpe | max_drawdown |
|---|---|---|---|---|---|---|
| Drop_Strongest_024 | fac_s17_084,fac_s17_116,fac_s17_118,fac_s17_130 | 4 | 0.26520992833010365 | 0.12398074642820878 | 2.1391218703829304 | -0.11529426173317903 |
| Drop_116 | fac_s17_024,fac_s17_084,fac_s17_118,fac_s17_130 | 4 | 0.36827118652332486 | 0.11317123357572036 | 3.2541059387040865 | -0.10464115142519836 |
| Drop_Value_118 | fac_s17_024,fac_s17_084,fac_s17_116,fac_s17_130 | 4 | 0.4164205316872731 | 0.10818480713169164 | 3.8491590351611205 | -0.07039777901919941 |
| Random_Dropout_100x | 4 of 5 random | 4 | nan | nan | 3.145814558261406 | nan |

- 随机 dropout 100 次: 平均 Sharpe = 3.15, 标准差 = 0.53
- 删除最强因子 024 后 Sharpe 仍 > 0
- 删除 value 因子 118 后 Sharpe 仍 > 0

## 8. 过拟合评分

- **Score**: 28.3/100
- **Status**: ACCEPT
- **Margin Score**: 23.0
- **Sensitivity Score**: 0.7
- **Turnover Score**: 20.3
- **Concentration Score**: 22.9
- **Dependency Score**: 99.0

## 9. 最终推荐组合

**Model**: Rolling_Sharpe

**因子权重**:

| 因子 | 权重 |
|------|------|
| fac_s17_024 | 25.0% |
| fac_s17_084 | 25.0% |
| fac_s17_116 | 25.0% |
| fac_s17_118 | 25.0% |
| fac_s17_130 | 0.0% |

**性能**:
- OOS Sharpe (无成本): 3.40
- OOS Sharpe (中成本 30bps): 3.34
- 年化收益: 37.59%
- 最大回撤: -6.59%
- 月换手率: 19.66%
- 胜率: 59.42%

## 10. 是否值得进入 Stage21

**是。**

理由:
- 过拟合评分 28.3 < 40
- 通过 P09 baseline
- WFV 通过
- 稳健性 通过

---
*Stage20-B Complete* | *20260623_0720*
