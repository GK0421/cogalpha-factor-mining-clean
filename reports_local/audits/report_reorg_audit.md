# 报告重组审计

**项目**: D:\workspace\cogalpha-factor-mining-clean
**审计时间**: 2026-06-22 07:40 (Asia/Shanghai)

---

## 一、报告总览

| 类型 | 数量 | 说明 |
|------|------|------|
| 最终报告 | 11 | FINAL_RELEASE, 各stage报告等 |
| 审计报告 | 19 | 输出和运行中的审计输出 |
| 因子报告 | 4 | factor_card, factor_report等 |
| Holdout报告 | 2 | holdout审计输出 |
| 自动化测试输出 | 8 | paper_reporting测试 |
| 安全性报告 | 2 | security_scan结果 |
| 数据质量报告 | 13 | data_quality_report |
| 文档 | 18 | docs/下markdown |
| 论文草稿 | 20 | paper_project/appendix/, figures/ |
| 重组报告 | 1 (新增) | reports_local/audits/ |
| 其他 | 45 | 运行记录、README等 |
| **总计** | **151** | |

## 二、现有报告分布

### 根目录报告 (10个顶层 .md)
| 文件 | 类型 |
|------|------|
| CHANGELOG.md | 变更日志 |
| FINAL_RELEASE_RC1_REPORT.md | ✅ 最终报告 |
| MIGRATION_REPORT.md | 迁移报告 |
| PR_FINAL_REVIEW.md | ✅ 最终审阅 |
| README.md | 项目说明 |
| SECURITY_REVIEW.md | 安全审阅 |
| STAGE3_RECOVERY_REPORT.md | 恢复报告 |
| STAGE5_FINAL_REVIEW.md | ✅ 最终审阅 |
| STAGE6_FINAL_REVIEW.md | ✅ 最终审阅 |
| STAGE7_RECOVERY_REPORT.md | 恢复报告 |
| VALIDATION_REPORT.md | 验证报告 |

### reports/ 目录 (10个)
| 文件 | 类型 |
|------|------|
| reports/AKSHARE_FULL_MARKET_EXECUTION_REPORT.md | ✅ 最终报告 |
| reports/TEAJOIN_TUSHARE_FULL_MARKET_EXECUTION_REPORT.md | ✅ 最终报告 |
| reports/akshare_diagnosis/*.md, *.json | 诊断 |
| reports/blockers/AKSHARE_FULL_MARKET_BLOCKER.md | 阻塞项 |
| reports/data_quality/*.md, *.json | 数据质量 |
| reports/security/security_scan_final_teajoin_2020_2024.md | 安全 |
| reports/teajoin_diagnosis/*.md, *.json | 诊断 |

### results/experiments/ 报告 (57个)
- 12个实验运行目录，每个含 data_quality_report.md, factor_audit_report.md, leakage_report.md, prompt_audit.jsonl
- 2个 extra: factor_library.json

### outputs/ 报告 (50个)
- paper_reporting/cli_test, file_test, monkey_test, paper_report_example: 每个含8个报告部分
- holdout_audit/
- rc_check/

### runs/ 报告 (4个)
- stage17_factor_repair 下的 multiple_testing/ 和 security/ 报告

## 三、重复/冗余报告

| 重复组 | 文件 | 建议 |
|--------|------|------|
| Baseline报告 | archive/.../baselines/ 与 results/baselines/ | archive版本为备份保留；results版本为活跃版本 |
| Multiple Testing报告 | archive/.../multiple_testing/ 与 results/multiple_testing/ | 同上 |
| Robutness报告 | archive/.../robustness/ 与 results/robustness/ | 同上 |

## 四、报告位置映射建议

**目标标准化（只创建新目录，不移动源文件）**：

| 建议类型 | 目标目录 | 对应源 |
|----------|----------|--------|
| ✅ 最终报告 | `reports_local/final/` | 新建，存放重组最终报告 |
| ✅ 审计报告 | `reports_local/audits/` | 新建，存放数据/日志审计 |
| ✅ 进度报告 | `reports_local/progress/` | 新建（可后续使用） |
| ✅ 验证报告 | `reports_local/validation/` | 新建（可后续使用） |
| ⬜ 现有报告 | 保持原位置 | 路径依赖+脚本引用 |

## 五、结论

**不移动任何现有报告文件**。所有报告当前路径都有脚本引用或git跟踪。
标准化目录 `reports_local/` 用于存放本次重组生成的新报告。
