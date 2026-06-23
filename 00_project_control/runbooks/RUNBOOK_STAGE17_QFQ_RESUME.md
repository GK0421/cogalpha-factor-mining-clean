# Stage17 QFQ 下载恢复运行手册

**最后更新**: 2026-06-22 (Updated after bugfix)
**下载脚本**: `scripts_local/download_qfq_teajoin_tushare_stage17.py`
**数据源**: TeaJoin (Tushare代理)
**目标**: 下载2020-2024年所有A股的QFQ复权数据

---

## 一、当前状态 (2026-06-22 更新)

### Bug 已修复
- **问题**: `_update_run_state()` 中 `state["qfq_status"].update(kwargs)` 引发的 `AttributeError`
- **根因**: `state["qfq_status"]` 缺乏类型保护，旧状态数据被命名空间污染
- **修复**: 新增 `normalize_qfq_status()` 做跨版本兼容

### 实际进度 (三方核验)

| 指标 | 数值 | 目标 | 完成度 |
|------|------|------|--------|
| Raw CSV 有效文件 | **3,663** | >3,000 | 🟢 **100%** |
| Manifest 已下载 | **3,633** | >3,000 | 🟢 **100%** |
| Success CSV codes | **3,557** | >3,000 | 🟢 **100%** |
| **三方合并完成** | **3,663** | >3,000 | 🟢 **✅** |
| 失败(empty_data) | 67 | 可接受 | 🟡 |
| Cooldown | 375 | 历史记录 | 🟢 |
| 待下载 | **0** | - | 🟢 **无需下载** |

> **QFQ 数据收集已实际完成！** 可以使用合并阶段。

---

## 二、检查后台进程

```
# 查看上次运行日志
type data_teajoin_tushare\logs\qfq_stage17_bg.log

# 检查是否有python进程在运行
tasklist | findstr python
```

### 已知问题
✅ **已修复 (2026-06-22)**
- Bug: `_update_run_state()` 中 `state["qfq_status"].update(kwargs)` 引发的 `AttributeError`
- 修复: 新增 `normalize_qfq_status()` 函数做跨版本类型兼容
- 新增: `--dry-run` 和 `--retry-failed-only` 参数
- 新增: 状态文件自动备份到 `archive/reorg_backups/stage17_state_backups/`
- 新增: 三方核验 (raw CSV + result CSV + manifest)

---

## 三、查看进度

### 查看Manifest统计
```powershell
# 使用PowerShell查看manifest完成情况
$manifest = Get-Content "data_teajoin_tushare/logs/qfq_stage17_manifest.json" -Raw | ConvertFrom-Json
Write-Host "Total entries: $($manifest.PSObject.Properties.Count)"
$done = ($manifest.PSObject.Properties | Where-Object { $_.Value.legacy_done -or $_.Value.stage17_qfq_done }).Count
Write-Host "Done: $done"
```

### 查看成功/失败/冷却CSV
```powershell
$success = Import-Csv "data_teajoin_tushare/logs/qfq_stage17_success.csv"
$failed = Import-Csv "data_teajoin_tushare/logs/qfq_stage17_failed.csv"
$cooldown = Import-Csv "data_teajoin_tushare/logs/qfq_stage17_cooldown.csv"
Write-Host "Success: $($success.Count), Failed: $($failed.Count), Cooldown: $($cooldown.Count)"
```

### 查看QFQ raw CSV数量
```powershell
(Get-ChildItem "data_teajoin_tushare/raw/pro_bar_qfq_2020_2024/*.csv").Count
```

---

## 四、QFQ 下载已完成

> **数据收集与合并已全部完成 (2026-06-22)** ✅
>
> - Raw CSV 有效文件: **3,819**
> - Manifest done: **3,783**
> - 三方合并: **3,819**
> - 最终 Parquet: **4,214,291 firm-days, 3,819 stocks**
> - 日期范围: **2020-01-02 ~ 2024-12-31**
>
> **最终 parquet 路径**: `data_teajoin_tushare/processed/ashare_daily_qfq_2020_2024.parquet`

如需重试67只failed股票 (empty_data)，运行：
```powershell
C:/Users/gk_24/AppData/Local/Programs/Python/Python310/python.exe scripts_local/download_qfq_teajoin_tushare_stage17.py --retry-failed-only --retry 10 --workers 2
```

### 参数说明
| 参数 | 说明 |
|------|------|
| `--dry-run` | 只检查待下载列表，不调用API |
| `--resume` | 断点续传 |
| `--retry-failed-only` | 仅重试失败股票 |
| `--max-workers` / `--workers` | 最大并发数（默认1） |
| `--retry` | 重试次数 |
| `--sleep-min` / `--sleep-max` | 休眠时间范围（秒） |

### 后台运行脚本
```powershell
powershell -ExecutionPolicy Bypass -File scripts_local\run_stage17_qfq_resume.ps1
```

### 检查进度
```powershell
python scripts_local/check_stage17_qfq_progress.py
```

---

## 五、判断下载是否完成

### 通过manifest判断
```powershell
$manifest = Get-Content "data_teajoin_tushare/logs/qfq_stage17_manifest.json" -Raw | ConvertFrom-Json
$total = $manifest.PSObject.Properties.Count
$done = ($manifest.PSObject.Properties | Where-Object { $_.Value.legacy_done -or $_.Value.stage17_qfq_done }).Count
$failed = ($manifest.PSObject.Properties | Where-Object { $_.Value.stage17_qfq_failed }).Count
Write-Host "Total: $total, Done: $done, Failed: $failed, Pending: $($total - $done - $failed)"
```

### 通过parquet判断
```powershell
python -c "
import pandas as pd
df = pd.read_parquet('data_teajoin_tushare/processed/ashare_daily_qfq_2020_2024_partial.parquet')
print(f'Stocks: {df[\"stock_id\"].nunique() if \"stock_id\" in df.columns else \"N/A\"}')
print(f'Rows: {len(df)}')
print(f'Dates: {df[\"trade_date\"].nunique() if \"trade_date\" in df.columns else \"N/A\"}')
"
```

### 当前完成状态
| 条件 | 当前值 | 目标值 | 状态 |
|------|--------|--------|------|
| 唯一股票数 (raw CSV) | **3,663** | >3,000 | ✅ |
| 总行数 (parquet) | 待验证 | >5,000,000 | 🔶 需运行合并 |
| 日期范围 | 2020-01-02 至 2024-12-31 | 一致 | ✅ |

---

## 六、处理失败股票

查看失败原因：
```powershell
Import-Csv "data_teajoin_tushare/logs/qfq_stage17_failed.csv"
```

重试失败股票：
```powershell
python scripts_local/download_qfq_teajoin_tushare_stage17.py --retry-failed-only --retry 10
```

---

## 七、进入下一阶段

> 🟢 **QFQ 数据收集与合并已全部完成** — 可以进入因子挖掘流水线！

### 验证最终 parquet
```powershell
python -c "
import pandas as pd
df = pd.read_parquet('data_teajoin_tushare/processed/ashare_daily_qfq_2020_2024.parquet')
print(f'Stocks: {df[\"ts_code\"].nunique()}, Rows: {len(df)}')
print(f'Dates: {df[\"trade_date\"].min()} to {df[\"trade_date\"].max()}')
print(f'Avg stocks/day: {len(df) / df[\"trade_date\"].nunique():.0f}')
"
```

### 因子矩阵构建 (推荐入口)
```powershell
python scripts_local/evolution_stage17_factor_repair.py --config configs/real_data.full_market.yaml
```

### Baseline / Elite / Holdout
```powershell
python scripts_local/baseline_excluding_volume_shock_stage17.py
python scripts_local/holdout_audit_all_candidates_stage17.py
```

### 查看进度
```powershell
python scripts_local/check_stage17_qfq_progress.py
```

---

## 八、重置/重新开始

如需重置下载进度：
```powershell
# 备份manifest
copy data_teajoin_tushare/logs/qfq_stage17_manifest.json data_teajoin_tushare/logs/qfq_stage17_manifest.backup.json

# 清空manifest（重置重置前确认）
# echo {} > data_teajoin_tushare/logs/qfq_stage17_manifest.json

# 清空成功/失败记录
# echo "ts_code" > data_teajoin_tushare/logs/qfq_stage17_success.csv
# echo "ts_code,fail_reason" > data_teajoin_tushare/logs/qfq_stage17_failed.csv
```

**注意**: 重置前必须确认数据未在其他地方使用。
