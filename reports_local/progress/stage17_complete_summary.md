# Stage17 完成报告

**时间**: 2026-06-22 08:10
**项目**: D:\workspace\cogalpha-factor-mining-clean

## 一、QFQ 数据状态

| 指标 | 数值 | 状态 |
|------|------|------|
| Raw CSV 文件 | 3,819 | ✅ |
| Parquet 行数 | 4,214,291 | ✅ |
| 唯一股票 | 3,819 | ✅ (>3,000) |
| 交易日 | 1,212 | ✅ (2020-01-02 ~ 2024-12-31) |
| 失败股票 | 67 (empty_data) | 🟡 (合法空数据, 无需重试) |

## 二、因子挖掘流水线状态

| 阶段 | 产出 | 状态 |
|------|------|------|
| Generate | 150 factors | ✅ |
| Static-check | 150 passed | ✅ |
| Evaluate | 137 evaluated (83 successful) | ✅ |
| Elite library | 2 candidate, 0 strict | ✅ |
| Holdout | 14 passed (+ inverted) | ✅ |
| Baseline | ex_volume_shock | ✅ |
| Multiple testing | completed | ✅ |
| Security scan | completed | ✅ |

## 三、Top 因子

| 排名 | 因子 | Rank IC | Sharpe | T-stat | 覆盖率 |
|------|------|---------|--------|--------|--------|
| 1 | gap | +2.27% | 5.81 | 4.82 | 98% |
| 2 | price_impact_10d | +0.96% | 2.27 | 5.90 | 90% |
| 3 | amihud_illiquidity | +2.47% | 2.05 | 4.54 | 86% |
| 4 | price_impact_5d | +1.01% | 2.15 | 6.56 | 93% |
| 5 | reversal_max_1d | -0.22% | 3.07 | 3.13 | 98% |

## 四、Holdout 通过因子 (14个)

- gap, inv_abnormal_volume, inv_dollar_volume_10d, inv_dollar_volume_5d,
  inv_intraday_range, inv_turnover_5d, inv_volume_ratio_10d, inv_volume_ratio_20d,
  inv_volume_ratio_5d, inv_volume_ratio_60d, inv_volume_ratio_to_ma5,
  inv_volume_trend_10d, inv_volume_turnover, inv_volume_turnover_ratio

## 五、下一步

1. 如需重新运行完整流水线（使用 QFQ 数据）：
   `python scripts_local/evolution_stage17_factor_repair.py evaluate --resume`

2. 如需构建最终因子库：
   `python scripts_local/evolution_stage17_factor_repair.py build-library`

3. 查看 runbook：
   `00_project_control/runbooks/RUNBOOK_STAGE17_QFQ_RESUME.md`
