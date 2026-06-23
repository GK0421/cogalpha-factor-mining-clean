# 项目重组计划

**项目路径**: D:\workspace\cogalpha-factor-mining-clean
**计划生成时间**: 2026-06-22 07:35 (Asia/Shanghai)
**执行策略**: 只归档低风险文件，不允许删除任何文件，不允许移动核心资产

---

## 一、本次重组范围（严格限定）

### 允许的操作
1. 创建新目录（目标结构）
2. 归档 `__pycache__` 目录 → `archive/temp_files/__pycache_backups/`
3. 归档 `.pyc` 文件 → `archive/temp_files/`
4. 移动空目录到注意清单（不删除）
5. 复制文件到标准化目录（不覆盖已有文件）
6. 生成索引、清单、报告

### 禁止的操作
1. ❌ 不允许删除任何文件
2. ❌ 不允许移动核心资产（源码、数据、manifest、结果、配置）
3. ❌ 不允许覆盖已有数据
4. ❌ 不允许修改 `.env`
5. ❌ 不允许删除空目录
6. ❌ 不允许修改任何源码

---

## 二、目标目录映射方案

### 已存在的目录（保持原位置，不移动）
| 原路径 | 目标状态 | 理由 |
|--------|----------|------|
| src/ | 保持 | 核心源码 |
| tests/ | 保持 | 测试 |
| configs/ | 保持 | 配置 |
| data/ | 保持 | 数据 |
| data_akshare/ | 保持 | 数据（脚本路径依赖） |
| data_teajoin_tushare/ | 保持 | 数据（脚本路径依赖） |
| results/ | 保持 | 结果（脚本路径依赖） |
| runs/ | 保持 | 运行目录（路径依赖） |
| outputs/ | 保持 | 输出（路径依赖） |
| scripts_local/ | 保持 | 本地脚本 |
| docs/ | 保持 | 文档 |
| paper_project/ | 保持 | 论文项目 |
| prompts/ | 保持 | 提示模板 |
| reports/ | 保持 | 报告（路径依赖） |
| archive/ | 保持 | 已有归档 |
| figures/ | 保持 | 图表 |
| tables/ | 保持 | 表格 |

### 新建目录（标准化）
| 目录 | 用途 |
|------|------|
| logs_local/active/ | 活跃日志 |
| logs_local/archive/ | 归档日志 |
| logs_local/crash/ | 崩溃日志 |
| reports_local/audits/ | 审计报告 |
| reports_local/progress/ | 进度报告 |
| reports_local/validation/ | 验证报告 |
| reports_local/final/ | 最终报告 |
| 00_project_control/inventory/ | 文件清单 |
| 00_project_control/audit_logs/ | 审计日志 |
| 00_project_control/rollback/ | 回滚表/脚本 |
| 00_project_control/runbooks/ | 运行手册 |
| archive/old_scripts/ | 旧脚本 |
| archive/old_reports/ | 旧报告 |
| archive/old_logs/ | 旧日志 |
| archive/duplicate_files/ | 重复文件 |
| archive/temp_files/ | 临时文件 |

---

## 三、低风险文件归档清单

### 3.1 __pycache__ 归档
**风险等级**: 低（可自动重建）
**操作**: 复制整个 `__pycache__` 到 `archive/temp_files/`，源位置保留

所有 `__pycache__` 目录：
- src/cogalpha/agents/__pycache__/
- src/cogalpha/cli/__pycache__/
- src/cogalpha/data/__pycache__/
- src/cogalpha/evaluation/__pycache__/
- src/cogalpha/evolution/__pycache__/
- src/cogalpha/experiments/__pycache__/
- src/cogalpha/factors/__pycache__/
- src/cogalpha/holdout/__pycache__/
- src/cogalpha/llm/__pycache__/
- src/cogalpha/reporting/__pycache__/
- src/cogalpha/reports/__pycache__/
- src/cogalpha/__pycache__/
- tests/__pycache__/
- scripts_local/__pycache__/
- .pytest_cache/

### 3.2 日志归档
**风险等级**: 低

**保持原位（最近7天）**:
- runs/teajoin_full_2020_2024_20260621_1142/logs/ (5个log, 2026-06-21)
- runs/teajoin_stage17_factor_repair_20260621_1205/logs/ (3个log, 2026-06-21)
- data_teajoin_tushare/logs/ (manifest/success/failed/cooldown - 活跃数据, 继续保持)
- data_teajoin_tushare/logs/extend_daily_2020_2024.log (2026-06-21)
- data_teajoin_tushare/logs/qfq_stage17_bg.log (2026-06-21)

### 3.3 重复文件识别
**风险等级**: 中（只归档，不删除）

以下文件在 `archive/` 和 `results/` 中存在明显重复：
- `archive/.../baselines/baseline_results.csv` ↔ `results/baselines/baseline_results.csv`
- `archive/.../baselines/baseline_teajoin_2020_2024_results.csv` ↔ `results/baselines/baseline_teajoin_2020_2024_results.csv`
- `archive/.../baselines/baseline_teajoin_results.csv` ↔ `results/baselines/baseline_teajoin_results.csv`
- `archive/.../multiple_testing/` ↔ `results/multiple_testing/`
- `archive/.../robustness/` ↔ `results/robustness/`

**操作**: 仅记录差异，不移动源文件

---

## 四、不可移动的核心资产清单

| 类别 | 路径 | 禁止操作 |
|------|------|----------|
| 环境变量 | .env | 不读取内容，不移，不删 |
| Git配置 | .gitignore, .git/ | 不移，不删 |
| 项目配置 | pyproject.toml, configs/*.yaml | 不移，不删 |
| 核心源码 | src/cogalpha/**/*.py | 不移，不删 |
| 测试代码 | tests/**/*.py | 不移，不删 |
| 数据 | data/**/*, data_akshare/**, data_teajoin_tushare/** | 不移，不删 |
| Manifest | **/*manifest* | 不移，不删 |
| 结果 | results/** | 不移，不删 |
| 运行目录 | runs/** | 不移，不删 |
| 输出 | outputs/** | 不移，不删 |
| 脚本 | scripts_local/**  | 不移（不确定使用状态） |
| 报告 | reports/** | 不移（路径依赖） |
| 进度 | progress.json | 不移，不删 |
| 文档 | docs/**, paper_project/** | 不移，不删 |
| 提示模板 | prompts/** | 不移，不删 |

---

## 五、执行步骤

### Phase 1: 生成所有清单和报告（只读）
1. ✓ 已生成: `project_reorg_scan_report.md`
2. ✓ 已生成: `project_reorg_file_inventory_before.csv`
3. ✓ 已生成: `project_reorg_large_files.csv`
4. ✓ 已生成: `project_reorg_recent_files.csv`
5. ✓ 已生成: `project_reorg_suspected_temp_files.csv`
6. ✓ 已生成: `project_reorg_manifest_files.csv`
7. ✓ 已生成: `project_reorg_stage17_files.csv`

### Phase 2: 生成分类和审计报告
1. 生成 `project_file_classification.csv`
2. 生成 `data_asset_audit_report.md`
3. 生成 `data_asset_inventory.csv`
4. 生成 `data_duplicate_groups.csv`
5. 生成 `data_small_or_empty_files.csv`
6. 生成 `log_audit_report.md`
7. 生成 `log_inventory.csv`
8. 生成 `report_reorg_audit.md`
9. 生成 `report_inventory.csv`

### Phase 3: 执行低风险归档
1. 对于 `archive/temp_files/` 目录下的 `.pyc` 和 `__pycache__` 备份：复制到归档（源保留）
2. 记录所有操作到回滚表

### Phase 4: 生成总控文档
1. `00_project_control/PROJECT_STRUCTURE.md`
2. `00_project_control/runbooks/RUNBOOK_STAGE17_QFQ_RESUME.md`
3. `00_project_control/runbooks/RUNBOOK_PROJECT_REORG.md`
4. `00_project_control/rollback/project_reorg_rollback.csv`
5. `00_project_control/rollback/rollback_project_reorg.ps1`

### Phase 5: 生成最终报告
1. `reports_local/final/project_reorg_final_report.md`

---

## 六、风险分类

### 低风险（可归档）
- `__pycache__/` 目录复制备份（源保留）
- `.pyc` 文件复制备份（源保留）
- `.pytest_cache/` 复制备份

### 中风险（只归档不动源）
- 上述重复文件（只记录，不移动）

### 高风险（不动，只记录）
- 所有 data/ 下文件
- 所有 scripts_local/ 下脚本
- 所有 src/ 下源码
- 所有 configs/
- 所有 results/ 和 runs/ 和 outputs/
- .env
- progress.json

---

## 七、回滚策略

每个操作都记录到回滚表，包含：
- action_id (唯一标识)
- action_type (copy/archive/move)
- source_path (原路径)
- target_path (目标路径)
- file_hash_before (移动前SHA256)
- file_hash_after (移动后SHA256)
- timestamp
- reason
- reversible (是否可逆)
- rollback_command (逆操作命令)

所有操作只做"复制到归档"（保留源文件），确保完全可逆。
