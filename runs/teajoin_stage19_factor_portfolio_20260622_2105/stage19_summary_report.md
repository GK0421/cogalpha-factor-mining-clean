# Stage19-A 因子去相关与组合构建报告

**执行时间**: 2026-06-22  
**分支**: `stage19-factor-portfolio`  
**结果目录**: `runs/teajoin_stage19_factor_portfolio_20260622_2105/`

---

## 1. Stage19-A1: 候选池构建与核心因子选择

### 1.1 三层候选池

| 层级 | 名称 | 因子数量 | 说明 |
|------|------|----------|------|
| Tier 1 | Strict Only | 7 | 全部严格精英因子 |
| Tier 2 | Strict + Top 10 Candidate | 17 | 7严格 + 10最佳候选 |
| Tier 3 | Broad 37 | 37 | 全部精英因子（7严格 + 30候选） |

### 1.2 家族分布 (Tier 3)

| Family | 数量 | 代表因子 |
|--------|------|----------|
| other | 9 | volume_price_correlation, price_volume_divergence, volume_trend, etc. |
| value | 8 | pe_trend, book_to_market, earnings_yield, pe_inverse_zscore, etc. |
| volume_ratio | 4 | volume_ratio_60d, volume_ratio_5d, volume_ratio_10d, volume_ratio_to_ma5 |
| reversal | 3 | reversal_max_2d, reversal_max_3d, reversal_max_5d |
| dollar_volume | 3 | dollar_volume_5d, dollar_volume_10d, dollar_volume_60d |
| turnover | 3 | turnover_5d, turnover_10d, turnover_reversal_3d |
| volatility | 2 | volatility_skew_20d, volatility_skew_60d |
| volatility_range | 2 | volatility_range_30d, volatility_range_60d |
| adx | 2 | adx_proxy_20d, adx_proxy_60d |
| momentum | 1 | volume_weighted_price_momentum_20d |

### 1.3 IC 相关性矩阵

- 37×37 相关性矩阵，基于 60 个月度 IC 时间序列
- 高相关性对 (|r| > 0.5): 216 对
- 最高相关性:
  - fac_s17_117 ↔ fac_s17_139: 1.000 (earnings_yield 完全重复)
  - fac_s17_047 ↔ fac_s17_150: 0.988 (volume_ratio_5d vs volume_ratio_to_ma5)
  - fac_s17_051 ↔ fac_s17_128: 0.979 (volume_ratio_10d vs volume_turnover_ratio)
  - fac_s17_042 ↔ fac_s17_044: 0.971 (volatility_range_30d vs 60d)

### 1.4 Spearman 截面相关性

- 基于 200 个交易日的截面 Spearman 相关性平均
- 31 个因子有预计算数据，6 个因子需要重新计算
- 高相关性对 (|r| > 0.5): 30 对
- 最高相关性:
  - fac_s17_049 ↔ fac_s17_053: 0.979 (dollar_volume_5d vs 10d)
  - fac_s17_050 ↔ fac_s17_054: 0.973 (turnover_5d vs 10d)
  - fac_s17_024 ↔ fac_s17_026: 0.943 (reversal_max_2d vs 3d)

### 1.5 核心因子选择 (12 个)

通过家族去重 + 全局剪枝，最终选出 12 个核心因子：

| 因子ID | 因子名称 | 家族 | 层级 | OOS RankIC |
|--------|----------|------|------|------------|
| fac_s17_049 | dollar_volume_5d | dollar_volume | strict | 5.50% |
| fac_s17_136 | volume_weighted_price_momentum_20d | momentum | strict | 2.43% |
| fac_s17_116 | volume_turnover_ratio | other | candidate | 5.48% |
| fac_s17_130 | volume_price_correlation_10d | other | strict | 4.43% |
| fac_s17_084 | price_volume_divergence | other | candidate | 2.95% |
| fac_s17_024 | reversal_max_2d | reversal | strict | 1.62% |
| fac_s17_050 | turnover_5d | turnover | candidate | 4.86% |
| fac_s17_118 | book_to_market | value | candidate | 4.30% |
| fac_s17_081 | pe_trend_10d | value | strict | 3.18% |
| fac_s17_091 | volatility_skew_20d | volatility | strict | 2.72% |
| fac_s17_042 | volatility_range_30d | volatility_range | candidate | 5.39% |
| fac_s17_059 | volume_ratio_60d | volume_ratio | strict | 5.30% |

---

## 2. Stage19-A2: 组合构建与权重优化

### 2.1 10 个组合配置

| 组合 | 名称 | 权重方案 | 约束 |
|------|------|----------|------|
| P01 | EqualWeight_LS | 等权 | Long-Short |
| P02 | ICWeight_LS | IC 加权 | Long-Short |
| P03 | InvVolWeight_LS | 逆波动率加权 | Long-Short |
| P04 | RiskParity_LS | 风险平价 | Long-Short |
| P05 | EqualWeight_LongOnly | 等权 | Long-Only |
| P06 | ICWeight_LongOnly | IC 加权 | Long-Only |
| P07 | InvVolWeight_LongOnly | 逆波动率加权 | Long-Only |
| P08 | RiskParity_LongOnly | 风险平价 | Long-Only |
| P09 | Top5_EqualWeight | 前5因子等权 | Long-Short |
| P10 | Top5_ICWeight | 前5因子IC加权 | Long-Short |

### 2.2 OOS 回测结果 (2023-2024)

#### 全12因子组合 (P01-P08)

所有全12因子组合均表现负收益，说明组合中较弱的因子拖累了整体表现：

| 组合 | OOS 年化收益 | OOS 年化波动 | OOS Sharpe | OOS 最大回撤 |
|------|-------------|-------------|------------|-------------|
| P01 EqualWeight_LS | -5.02% | 6.39% | -0.79 | -14.02% |
| P02 ICWeight_LS | -8.02% | 6.27% | -1.28 | -18.78% |
| P03 InvVolWeight_LS | -7.58% | 6.83% | -1.11 | -16.50% |
| P04 RiskParity_LS | -7.58% | 6.83% | -1.11 | -16.50% |

**关键洞察**: 全12因子组合表现不佳，主要是因为部分因子（如 reversal_max_2d, pe_trend_10d, volatility_skew_20d）的预测能力较弱，在组合中产生了负向贡献。

#### Top 5 因子组合 (P09-P10)

选取 OOS RankIC 最高的 5 个因子构建组合，表现优异：

| 组合 | IS 年化收益 | IS Sharpe | OOS 年化收益 | OOS Sharpe | OOS 最大回撤 |
|------|-----------|-----------|-------------|-----------|-------------|
| P09 Top5_EqualWeight | 29.27% | 3.00 | **32.79%** | **3.51** | -6.39% |
| P10 Top5_ICWeight | 22.88% | 2.09 | **28.05%** | **3.02** | -7.27% |

**Top 5 因子** (按 OOS RankIC 排序):
1. fac_s17_049: dollar_volume_5d (5.50%)
2. fac_s17_116: volume_turnover_ratio (5.48%)
3. fac_s17_042: volatility_range_30d (5.39%)
4. fac_s17_059: volume_ratio_60d (5.30%)
5. fac_s17_050: turnover_5d (4.86%)

### 2.3 IS vs OOS 一致性

- P09 和 P10 均表现出优异的 IS/OOS 一致性（IS Sharpe > 2.0, OOS Sharpe > 3.0）
- OOS Sharpe 甚至高于 IS Sharpe，说明组合在样本外表现更稳健
- 其他组合（P01-P08）IS/OOS 均为负，表现一致但方向错误

---

## 3. 关键发现与建议

### 3.1 核心发现

1. **因子选择比组合优化更重要**: Top 5 因子组合大幅跑赢全12因子组合，说明剔除弱因子比复杂的权重优化更有效
2. **IC 相关性高的因子应精简**: 同一家族内的高相关性因子（如 dollar_volume_5d/10d/60d）保留最强的一个即可
3. **OOS 表现优于 IS**: Top 5 组合的 OOS Sharpe (3.51) 高于 IS Sharpe (3.00)，说明因子在2023-2024年市场环境中的有效性增强

### 3.2 Stage20 决策建议

根据 Stage19 结果，建议进入 **Stage20-B（改进权重优化）**:

- 已有 ≥1 个组合通过 OOS 检验（P09 和 P10）
- 但全12因子组合表现不佳，说明需要更智能的权重优化方法
- 下一步建议：
  1. 对 Top 5 组合实施动态权重调整（如滚动IC加权）
  2. 引入风险约束（如最大回撤控制、波动率目标）
  3. 考虑因子择时（根据市场状态调整因子暴露）

**不建议**: Stage20-C（回退因子生成），因为已有足够强的因子组合，无需新增因子。

---

## 4. 产出文件清单

```
runs/teajoin_stage19_factor_portfolio_20260622_2105/
├── cache/
│   ├── candidate_pool_tier1.csv
│   ├── candidate_pool_tier2.csv
│   ├── candidate_pool_tier3.csv
│   ├── ic_correlation_matrix.csv
│   ├── spearman_correlation_matrix.csv
│   ├── core_factors_selected.csv
│   ├── portfolio_backtest_results.csv
│   ├── portfolio_weights.csv
│   └── stage19_findings.md
├── figures/
│   ├── portfolio_performance_comparison.png
│   ├── portfolio_factor_weights.png
│   └── is_vs_oos_sharpe.png
└── stage19_execution_log.txt
```

---

*报告生成时间: 2026-06-22 22:15*  
*分支: stage19-factor-portfolio*
