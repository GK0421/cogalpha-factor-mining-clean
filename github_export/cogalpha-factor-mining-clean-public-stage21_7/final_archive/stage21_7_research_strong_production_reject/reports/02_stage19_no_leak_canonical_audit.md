# Stage19-B1 最终审计报告

**执行时间**: 2026-06-22  
**审计分支**: `stage19-factor-portfolio` (commit 5a26079)  
**B1 目录**: `runs/teajoin_stage19_factor_portfolio_20260622_2105/stage19_B1_no_leak_canonical_audit/`

---

## 1. Stage19-B1 是否完成

**已完成**

- 文件盘点: 14 个相关文件
- P09 一致性检查: 12 项对比
- P09 差异诊断: 已定位根因
- P10 泄露追踪: 已确认
- Canonical 冻结: P09/P10 各 1 个
- 统一回测: 5 个组合
- 报告修正: 已生成
- 最终报告: 已生成

## 2. P09_Original 与 P09_IS_ONLY 差异原因

**D. P09_IS_ONLY 生成脚本有错误**

B0 审计脚本 line 245: `factor_list = list(parquet_map.keys())` 仅包含 11 个因子，
缺少 `fac_s17_116`（该因子从 panel 计算后未加入 `factor_list`）。

后果：
- B0 P09 的 Top 5 从 11 个因子中选择，而非 12 个
- `fac_s17_116` (高 IS Sharpe) 被 `fac_s17_081` (负 IS Sharpe) 替代
- OOS 表现因此不同

P09_Original 本身是无泄露的，无需修正。

## 3. P10_Original 泄露是否确认

**确认**。权重使用 OOS RankIC。

证据路径：
- stage19_factor_portfolio.py, line ~632: `'ic': core_factors['oos_rankic'].values[0]`
- line ~645: `ic_vals = np.array([factor_stats[f]['ic'] for f in factor_list])`
- line ~684: `w_top5_ic[i] = ic_vals[i]`

## 4. Canonical P09/P10 最终定义

**P09_CANONICAL_IS_ONLY**:
- 因子: fac_s17_024, fac_s17_084, fac_s17_116, fac_s17_118, fac_s17_130
- 权重: 各 20%
- 选择: IS Sharpe Top 5
- 权重: 等权
- 泄露: 无

**P10_CANONICAL_IS_ONLY**:
- 因子: fac_s17_024, fac_s17_084, fac_s17_116, fac_s17_118, fac_s17_130
- 权重: IS Sharpe 比例，单因子上限 30%
- 选择: IS Sharpe Top 5
- 权重: IS Sharpe (IS-only)
- 泄露: 无

## 5. 统一回测结果

| 组合 | IS Sharpe | OOS AnnRet | OOS Sharpe | OOS MaxDD |
|------|-----------|------------|------------|-----------|
| fac_s17_049 单因子 | -2.85 | -56.21% | -2.97 | -66.83% |
| P09_CANONICAL_IS_ONLY | 3.00 | 32.79% | 3.51 | -6.39% |
| P10_CANONICAL_IS_ONLY | 4.13 | 48.31% | 3.89 | -7.58% |
| P12_EqualWeight | -1.37 | -5.02% | -0.79 | -14.02% |
| P10_Original_LeakageRef | 2.09 | 28.05% | 3.02 | -7.27% |

## 6. fac_s17_049 是否被击败

**是**（在统一口径下）
- P09_CANONICAL: OOS Sharpe 3.51 > fac_s17_049 Sharpe -2.97
- P10_CANONICAL: OOS Sharpe 3.89 > fac_s17_049 Sharpe -2.97

## 7. 12 因子等权是否仍亏损

**是**。OOS Sharpe = -0.79 (负值)。
原因：8/12 因子 OOS Sharpe 为负，等权组合被弱因子拖累。

## 8. Stage19-A 报告是否已修正

**是**。修正版报告: `stage19_A_report_REVISED_after_B1.md`

修正内容：
1. 标注 P10_Original 泄露
2. 降级 P10_Original 为 leakage reference
3. 补充 P09_CANONICAL 和 P10_CANONICAL
4. 统一口径比较
5. 说明 Stage19-A2 与 Stage18 方法差异

## 9. 是否允许进入 Stage20-B

**允许**

- P09_CANONICAL 无泄露，OOS Sharpe = 3.51
- P10_CANONICAL 无泄露，OOS Sharpe = 3.89
- 均显著优于 fac_s17_049 单因子
- 12 因子等权亏损说明需要更智能的权重优化

## 10. Stage20-B 边界条件

- 使用 IS-only 指标选择因子和权重
- 动态权重调整（滚动窗口）
- 风险约束：最大回撤控制、波动率目标
- 单因子权重上限 30%
- 家族权重上限 35%
- 每次调仓前必须验证无泄露

## 11. 是否执行 push

**否**。本阶段仅本地审计，不执行 push。

## 12. 产出文件清单

```
stage19_B1_no_leak_canonical_audit/
├── stage19_B1_file_inventory.csv
├── stage19_B1_P09_consistency_check.csv
├── stage19_B1_P09_discrepancy_diagnosis.md
├── stage19_B1_P10_leakage_trace.md
├── stage19_B1_canonical_portfolios.json
├── stage19_B1_canonical_portfolios.csv
├── stage19_B1_unified_backtest_results.csv
├── stage19_B1_full12_failure_diagnosis.csv
├── stage19_A_report_REVISED_after_B1.md
└── stage19_B1_final_audit_report.md
```

---

*Stage19-B1 审计完成* | *2026-06-22*
