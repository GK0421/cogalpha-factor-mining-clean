# 项目重组运行手册

**最后更新**: 2026-06-22
**执行时间**: 2026-06-22 07:40 (Asia/Shanghai)

---

## 一、本次重组做了什么

### 1.1 只读扫描
- 扫描全项目6,508个文件
- 生成完整的文件清单、分类表、大文件清单、临时文件清单、Manifest清单、Stage17文件清单

### 1.2 创建标准化目录
| 新目录 | 用途 |
|--------|------|
| `00_project_control/inventory/` | 文件清单/分类/资产清单 |
| `00_project_control/rollback/` | 回滚表/回滚脚本 |
| `00_project_control/runbooks/` | 运行手册 |
| `00_project_control/audit_logs/` | 审计日志（将来） |
| `logs_local/active/` | 活跃日志 |
| `logs_local/archive/` | 归档日志 |
| `logs_local/crash/` | 崩溃日志 |
| `reports_local/audits/` | 审计报告 |
| `reports_local/progress/` | 进度报告 |
| `reports_local/validation/` | 验证报告 |
| `reports_local/final/` | 最终报告 |
| `archive/old_scripts/` | 旧脚本 |
| `archive/old_reports/` | 旧报告 |
| `archive/old_logs/` | 旧日志 |
| `archive/duplicate_files/` | 重复文件 |
| `archive/temp_files/` | 临时文件 |
| `archive/reorg_backups/` | 重组备份 |

### 1.3 生成报告清单
| 文件 | 说明 |
|------|------|
| `reports_local/project_reorg_scan_report.md` | 只读扫描报告 |
| `reports_local/project_reorg_large_files.csv` | 大文件清单 |
| `reports_local/project_reorg_recent_files.csv` | 近期修改文件 |
| `reports_local/project_reorg_suspected_temp_files.csv` | 疑似临时文件 |
| `reports_local/project_reorg_manifest_files.csv` | Manifest清单 |
| `reports_local/project_reorg_stage17_files.csv` | Stage17文件清单 |
| `reports_local/audits/project_reorg_plan.md` | 重组计划 |
| `reports_local/audits/data_asset_audit_report.md` | 数据资产审计 |
| `reports_local/audits/log_audit_report.md` | 日志审计 |
| `reports_local/audits/report_reorg_audit.md` | 报告重组审计 |
| `reports_local/final/project_reorg_final_report.md` | 最终报告 |
| `00_project_control/inventory/project_reorg_file_inventory_before.csv` | 完整文件清单(前) |
| `00_project_control/inventory/project_file_classification.csv` | 文件分类(A-T) |
| `00_project_control/inventory/project_reorg_action_plan.csv` | 动作计划 |
| `00_project_control/inventory/data_asset_inventory.csv` | 数据资产清单 |
| `00_project_control/inventory/data_duplicate_groups.csv` | 数据重复分组 |
| `00_project_control/inventory/data_small_or_empty_files.csv` | 小/空文件 |
| `00_project_control/inventory/log_inventory.csv` | 日志清单 |
| `00_project_control/inventory/report_inventory.csv` | 报告清单 |
| `00_project_control/inventory/project_reorg_file_inventory_after.csv` | 重组后清单 |

### 1.4 生成文档
| 文档 | 内容 |
|------|------|
| `00_project_control/PROJECT_STRUCTURE.md` | 项目结构总览 |
| `00_project_control/runbooks/RUNBOOK_STAGE17_QFQ_RESUME.md` | Stage17 QFQ恢复手册 |
| `00_project_control/runbooks/RUNBOOK_PROJECT_REORG.md` | 本次重组手册 |
| `00_project_control/rollback/project_reorg_rollback.csv` | 完整回滚表 |
| `00_project_control/rollback/rollback_project_reorg.ps1` | PowerShell回滚脚本 |

---

## 二、哪些文件被移动

**本次重组不移动任何文件。** 所有操作均为：
- ✅ 创建新目录
- ✅ 生成报告（不覆盖任何现有文件）
- ✅ 分类和标记（不做物理移动）

---

## 三、哪些文件被归档

**本次重组不做任何文件归档操作**（仅生成清单和分类）。
原因：所有核心资产都有脚本路径依赖，低风险临时文件（.pyc, __pycache__）保持原位置。

---

## 四、哪些文件未处理

以下类型文件未被处理（有意保留原位置）：
- 所有 `src/` 下源码
- 所有 `tests/` 测试
- 所有 `data/`, `data_akshare/`, `data_teajoin_tushare/` 数据
- 所有 `scripts_local/` 脚本
- 所有 `configs/` 配置
- 所有 `results/`, `runs/`, `outputs/` 结果
- 所有 `reports/` 报告
- `.env`
- `progress.json`

---

## 五、哪些文件需要人工确认

分类为"S"级（需要人工确认）的文件共38个，包括：
- 部分根目录的Markdown文件
- 部分边界CSV文件
- 数据日志目录中的异常CSV

这些文件维持原位置不变。

---

## 六、如何回滚

### 完整回滚
```powershell
# 以管理员身份运行
powershell -ExecutionPolicy Bypass -File "00_project_control\rollback\rollback_project_reorg.ps1"
```

### 回滚内容
- 删除所有新生成的报告文件
- 删除所有新建的空目录
- 不会恢复 git 跟踪的源文件
- 不会删除任何用户数据

### 手动回滚
如需更精细控制，参考 `00_project_control/rollback/project_reorg_rollback.csv` 中的 `rollback_command` 列。
