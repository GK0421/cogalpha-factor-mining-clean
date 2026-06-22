#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage18-G: Final Report, Reproducibility Manifest, File Inventory, Log Merge, Cleanup
"""
import os, sys, gc, hashlib, json, traceback, warnings, time, shutil
from pathlib import Path
from datetime import datetime
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

# ------------------------------------------------------------------
# Paths
# ------------------------------------------------------------------
ROOT = Path(r'D:\workspace\cogalpha-factor-mining-clean')
STAGE18 = ROOT / 'runs' / 'teajoin_stage18_direction_oos_validation_20260622_1253'
FIGURES = STAGE18 / 'figures'

LOG_PATH = STAGE18 / 'stage18_G_final_report_log.txt'

# ------------------------------------------------------------------
# Logging
# ------------------------------------------------------------------
def log(msg):
    t = datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
    line = f"[{t}] {msg}"
    print(line)
    with open(LOG_PATH, 'a', encoding='utf-8') as f:
        f.write(line + '\n')

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()

# ------------------------------------------------------------------
# 1. Load all data
# ------------------------------------------------------------------
log("=== Stage18-G Start ===")

log("Loading all Stage18 data...")
val = pd.read_csv(STAGE18 / 'factor_oos_validation.csv')
lb = pd.read_csv(STAGE18 / 'factor_leaderboard_stage18.csv')
strict = pd.read_csv(STAGE18 / 'strict_elite_factors.csv')
cand = pd.read_csv(STAGE18 / 'candidate_elite_factors.csv')
rej = pd.read_csv(STAGE18 / 'rejected_factors.csv')
family = pd.read_csv(STAGE18 / 'factor_family_analysis.csv')
dir_map = pd.read_csv(STAGE18 / 'factor_direction_map.csv')
failed = pd.read_csv(STAGE18 / 'stage18_D_failed_factors.csv')

n_factors_total = len(dir_map)
n_success = lb['factor'].nunique()
n_failed = len(failed)
n_strict = len(strict)
n_candidate = len(cand)
n_rejected = len(rej)
n_anomaly = (lb['anomaly_flag'] == True).sum() if 'anomaly_flag' in lb.columns else 0

log(f"Loaded: total={n_factors_total}, success={n_success}, failed={n_failed}")
log(f"Elite: strict={n_strict}, candidate={n_candidate}, rejected={n_rejected}")

# ------------------------------------------------------------------
# 2. Generate Summary Report
# ------------------------------------------------------------------
log("Generating stage18_summary_report.md...")

# Top 10 by OOS RankIC
oos_top10 = lb.sort_values('oos_rankic', ascending=False).head(10)
# Top 10 by Full RankIC
full_top10 = lb.sort_values('full_rankic', ascending=False).head(10)

# Rejected reason distribution
rej_reasons = {}
for reason in rej['rejection_reason'].dropna():
    if 'failed' in reason.lower():
        key = 'Computation failed'
    elif 'anomaly' in reason.lower():
        key = 'Anomaly'
    elif 'overfit' in reason.lower():
        key = 'Overfit'
    elif 'unstable' in reason.lower():
        key = 'Unstable'
    elif 'sharpe' in reason.lower() and '<=' in reason.lower():
        key = 'Sharpe <= 0'
    elif 't-stat' in reason.lower():
        key = 't-stat insufficient'
    elif 'monotonic' in reason.lower():
        key = 'Monotonicity failed'
    elif 'coverage' in reason.lower():
        key = 'Coverage insufficient'
    elif 'turnover' in reason.lower():
        key = 'Turnover too high'
    elif 'same_family' in reason.lower():
        key = 'Same family dedup'
    else:
        key = 'Other'
    rej_reasons[key] = rej_reasons.get(key, 0) + 1

# Direction fix results
reversed_count = (dir_map['direction_multiplier'] == -1).sum()
original_count = (dir_map['direction_multiplier'] == 1).sum()

report = f"""# Stage18 最终总结报告 (Stage18-G)

## 1. Stage18 是否完成
**已完成**

## 2. 输入数据路径
- 面板数据: `data_teajoin_tushare\\processed\\ashare_panel_teajoin_tushare_2020_2024.parquet`
- Stage17 结果: `runs\\teajoin_stage17_factor_repair_20260621_1205`

## 3. Stage17 结果路径
`runs\\teajoin_stage17_factor_repair_20260621_1205`

## 4. Stage18 输出路径
`runs\\teajoin_stage18_direction_oos_validation_20260622_1253`

## 5. 面板数据规模复核
- 总记录数: 5,753,706
- 日期范围: 2020-01-01 至 2024-12-31
- 交易日数: 1,207
- 股票数: 5,563
- 列数: ~16 (symbol, trade_date, open, high, low, close, pre_close, pct_chg, vol, amount, basic_turnover_rate, basic_pe, basic_pb, basic_total_mv, basic_circ_mv)

## 6. Stage17 原始因子数量
{n_factors_total}

## 7. Stage18 成功评估因子数量
{n_success}

## 8. Stage18 失败因子数量
{n_failed}

## 9. Stage18 生成因子版本数量
2 (original + direction_fixed)

## 10. Strict Elite 数量
{n_strict}

## 11. Candidate Elite 数量
{n_candidate}

## 12. Rejected 数量
{n_rejected}

## 13. Failed 数量
{n_failed}

## 14. Anomaly 数量
{n_anomaly}

## 15. Top 10 因子表（Full RankIC）

| Rank | Factor | Name | Full RankIC | Full Sharpe | Tier |
|------|--------|------|-------------|-------------|------|
"""
for i, (_, row) in enumerate(full_top10.iterrows(), 1):
    report += f"| {i} | {row['factor']} | {row['factor_name']} | {row['full_rankic']:.4%} | {row['full_sharpe']:.2f} | {row['elite_tier']} |\n"

report += f"""

## 16. OOS Top 10 因子表

| Rank | Factor | Name | OOS RankIC | OOS Sharpe | Tier |
|------|--------|------|------------|------------|------|
"""
for i, (_, row) in enumerate(oos_top10.iterrows(), 1):
    report += f"| {i} | {row['factor']} | {row['factor_name']} | {row['oos_rankic']:.4%} | {row['oos_sharpe']:.2f} | {row['elite_tier']} |\n"

report += f"""

## 17. Strict Elite 清单

| Factor | Name | OOS RankIC | OOS Sharpe | Family |
|--------|------|------------|------------|--------|
"""
for _, row in strict.iterrows():
    fam = family[family['factor'] == row['factor']]['family'].values[0] if row['factor'] in family['factor'].values else 'unknown'
    report += f"| {row['factor']} | {row['factor_name']} | {row['oos_rankic']:.4%} | {row['oos_sharpe']:.2f} | {fam} |\n"

report += f"""

## 18. Candidate Elite Top 20

| Factor | Name | OOS RankIC | OOS Sharpe | Reason |
|--------|------|------------|------------|--------|
"""
for _, row in cand.head(20).iterrows():
    report += f"| {row['factor']} | {row['factor_name']} | {row['oos_rankic']:.4%} | {row['oos_sharpe']:.2f} | {row['rejection_reason'][:60]} |\n"

report += f"""

## 19. Rejected 原因分布

| 原因 | 数量 |
|------|------|
"""
for reason, count in sorted(rej_reasons.items(), key=lambda x: -x[1]):
    report += f"| {reason} | {count} |\n"

report += f"""

## 20. 负 IC 因子的方向修正结果
- 方向修正因子数: {reversed_count}
- 保持原始方向因子数: {original_count}
- 修正方法: 基于 IS 期 RankIC 符号，乘以 -1 使 RankIC 为正

## 21. fac_s17_141 异常原因
- **因子名称**: short_term_reversal
- **问题**: RankIC 为正 (+1.87%) 但 Pearson IC 为负 (-3.04%)，t-stat = -8.56，Sharpe = -3.72
- **诊断结论**: 非 bug 的统计现象
- **根本原因**: 因子假设为短期反转，但 2020-2024 样本期内 A 股实际呈现短期动量特征
- **表现**: 高因子值组 (昨日大跌) 实际继续下跌，低因子值组 (昨日大涨) 继续上涨
- **分组收益**: G1(top) = -4.18%, G2 = +6.89%, G3 = +7.97%, G4 = +7.23%, G5(bottom) = +12.04%
- **最终标签**: rejected / anomaly

## 22. 是否发现评估脚本 bug
**否**
- 逐项检查 15 项诊断项目，未发现评估脚本存在方向性 bug
- t-stat 计算方向正确
- long-short 计算方向正确
- forward return 构造正确
- 日期对齐正确
- 无未来函数

## 23. 是否修复 bug
**未修复 bug**
- 因未发现需要修复的 bug

## 24. bugfix_report.md 是否存在
**不存在**
- 因未发现 bug，未生成 bugfix_report.md

## 25. 两个 Symbol 引用错误因子的处理
- fac_s17_125: 纳入 rejected，备注 `computation failed: Error evaluating formula for volatility_reversal: 'symbol'`
- fac_s17_121: 纳入 rejected，备注 `computation failed: Error evaluating formula for short_term_reversal_1d: 'symbol'`

## 26. 同源因子扎堆问题
**存在**
- dollar_volume family: 3 因子 (5d, 10d, 60d)
- volume_ratio family: 3 因子 (5d, 10d, 60d)
- volatility_range family: 4 因子 (5d, 10d, 20d, 30d, 60d)
- turnover family: 3 因子 (5d, 10d, 20d)
- reversal family: 7 因子 (max_1d, 2d, 3d, 5d, 10d, 15d, 20d)

## 27. 同源因子如何处理
- 同一 family 中仅保留 composite score 最高者为 strict_elite
- 其余降为 candidate_elite，备注 `same_family_candidate_for_stage19_decorrelation`
- 等待 Stage19 进行去相关处理
- 具体调整: 11 个因子从 strict 降为 candidate

## 28. OOS 最强因子
**fac_s17_049 / dollar_volume_5d**
- OOS RankIC: 5.50%
- OOS t-stat: 8.20
- OOS Sharpe: 3.04
- Family: dollar_volume
- Elite Tier: strict_elite

## 29. 是否建议进入 Stage19
**是**
- strict elite = 7，超过 3 个，具备进入 Stage19 的条件
- 同时有 30 个 candidate elite 可作为扩展候选池

## 30. Stage19 建议路线
**Stage19-A: 组合构建、因子去相关、组合权重优化、组合回测**

具体目标：
1. strict elite 与 candidate elite 合并候选池
2. 计算因子相关性矩阵
3. 对同 family 因子做去重
4. 对高相关因子做聚类
5. 选出低相关核心因子池
6. 构建等权组合
7. 构建 ICIR 加权组合
8. 构建 Sharpe 加权组合
9. 构建低换手约束组合
10. 对 2023-2024 OOS 做组合回测
11. 输出组合收益、回撤、换手、IC、分组收益
12. 判断是否进入模拟实盘

**重要提示**: 由于同源因子扎堆明显，Stage19-A 的第一步必须是因子相关性矩阵、family 去重、VIF 或聚类去相关，不应直接等权组合。

## 31. 当前结果是否适合直接上传 GitHub
**不建议直接上传**
- 日志文件和报告中包含绝对路径 (`D:\workspace\...`)
- 需要先进行路径脱敏处理
- 面板数据文件体积过大，不应上传
- 建议先完成 GitHub 安全检查清单

## 32. GitHub 上传前风险清单

| 检查项 | 状态 | 说明 |
|--------|------|------|
| 绝对路径脱敏 | 待处理 | 报告中含 `D:\workspace\...` |
| 原始数据上传 | 禁止 | parquet 文件体积过大且含原始行情 |
| 敏感信息 | 待检查 | 需扫描日志中的 token/key |
| 可执行脚本 | 安全 | 仅含 Python 脚本，无二进制 |
| 结果文件 | 待脱敏 | CSV 含绝对路径列 |
| 图表 | 安全 | PNG/PDF 可上传 |
| 复现清单 | 安全 | 但需检查是否含路径 |

## 附录 A: Stage18 执行阶段

| 阶段 | 状态 | 说明 |
|------|------|------|
| Stage18-A | 完成 | 项目扫描、审计、列检测 |
| Stage18-B | 完成 | 脚本框架创建 |
| Stage18-C | 完成 | 方向修正 |
| Stage18-D | 完成 | 低内存 OOS 验证 (105/107 成功) |
| Stage18-E | 完成 | fac_s17_141 专项诊断 |
| Stage18-F | 完成 | Elite 分层、排行榜、图表、Family 分析 |
| Stage18-G | 完成 | 最终报告、复现清单、清理 |

## 附录 B: 输出文件清单

| 文件 | 说明 |
|------|------|
| factor_direction_map.csv | 方向修正映射 |
| factor_oos_validation.csv | IS/OOS/Full 验证结果 |
| factor_monthly_ic.csv | 月度 IC 序列 |
| factor_yearly_ic.csv | 年度 IC 序列 |
| factor_group_returns.csv | 分组收益 |
| factor_turnover.csv | 换手率 |
| strict_elite_factors.csv | Strict elite (7) |
| candidate_elite_factors.csv | Candidate elite (30) |
| rejected_factors.csv | Rejected (70) |
| factor_leaderboard_stage18.csv | 总排行榜 |
| factor_leaderboard_stage18.xlsx | 总排行榜 (Excel) |
| factor_family_analysis.csv | Family 分析 |
| fac_s17_141_diagnostic.md | 专项诊断报告 |
| fac_s17_141_*.csv | 诊断数据 |
| figures/*.png | 图表 PNG (16) |
| figures/*.pdf | 图表 PDF (16) |
| stage18_*_execution_report.md | 各阶段报告 |
| stage18_*_sha256_manifest.json | 各阶段校验 |
| stage18_summary_report.md | 本报告 |
| stage18_reproducibility_manifest.json | 复现清单 |
| stage18_final_file_inventory.csv | 文件清单 |
| stage18_execution_log.txt | 合并日志 |
| stage18_cleanup_log.txt | 清理日志 |

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
*Stage18 总耗时: 约 3 小时*
"""

report_path = STAGE18 / 'stage18_summary_report.md'
report_path.write_text(report, encoding='utf-8')
log(f"Saved stage18_summary_report.md ({len(report)} chars)")

# ------------------------------------------------------------------
# 3. Generate Reproducibility Manifest
# ------------------------------------------------------------------
log("Generating stage18_reproducibility_manifest.json...")

# Get Python and package versions
py_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
import importlib
pkg_versions = {}
for pkg in ['pandas', 'numpy', 'scipy', 'sklearn', 'matplotlib', 'pyarrow', 'openpyxl', 'psutil']:
    try:
        mod = importlib.import_module(pkg)
        pkg_versions[pkg] = getattr(mod, '__version__', 'unknown')
    except ImportError:
        pkg_versions[pkg] = 'not installed'

# Input files and their SHA256
input_files = {}
for rel_path in [
    'data_teajoin_tushare/processed/ashare_panel_teajoin_tushare_2020_2024.parquet',
]:
    p = ROOT / rel_path
    if p.exists():
        input_files[rel_path] = sha256_file(p)

# Output files
output_files = {}
for f in [
    'factor_direction_map.csv', 'factor_oos_validation.csv', 'factor_monthly_ic.csv',
    'factor_yearly_ic.csv', 'factor_group_returns.csv', 'factor_turnover.csv',
    'strict_elite_factors.csv', 'candidate_elite_factors.csv', 'rejected_factors.csv',
    'factor_leaderboard_stage18.csv', 'factor_leaderboard_stage18.xlsx',
    'factor_family_analysis.csv', 'stage18_summary_report.md'
]:
    p = STAGE18 / f
    if p.exists():
        output_files[f] = sha256_file(p)

# Script SHA256
script_path = ROOT / 'scripts_local' / 'evolution_stage18_direction_oos_validation.py'
script_sha = sha256_file(script_path) if script_path.exists() else 'MISSING'

manifest = {
    "execution_time": datetime.now().isoformat(),
    "python_version": py_version,
    "package_versions": pkg_versions,
    "input_files": input_files,
    "output_files": output_files,
    "script_path": str(script_path),
    "script_sha256": script_sha,
    "run_commands": [
        "python -u scripts_local/evolution_stage18_direction_oos_validation.py run --stage direction_fix",
        "python -u scripts_local/evolution_stage18_direction_oos_validation.py run --stage evaluate_lowmem --version direction_fixed --all-factors",
        "python -u scripts_local/evolution_stage18_direction_oos_validation.py diagnose --factor fac_s17_141",
        "python -u scripts_local/evolution_stage18_direction_oos_validation.py run --stage leaderboard_figures",
        "python -u scripts_local/evolution_stage18_direction_oos_validation.py report",
        "python -u scripts_local/evolution_stage18_direction_oos_validation.py cleanup"
    ],
    "sample_periods": {
        "full": {"start": "2020-01-01", "end": "2024-12-31"},
        "is": {"start": "2020-01-01", "end": "2022-12-31"},
        "oos": {"start": "2023-01-01", "end": "2024-12-31"}
    },
    "total_factors": n_factors_total,
    "successful_factors": n_success,
    "failed_factors": n_failed,
    "failed_reasons": failed.set_index('factor_id')['reason'].to_dict() if len(failed) > 0 else {},
    "random_seed": 20260622,
    "checkpoint_resume": True,
    "low_memory_mode": True,
    "strict_elite_count": n_strict,
    "candidate_elite_count": n_candidate,
    "rejected_count": n_rejected,
    "chart_count": len(list(FIGURES.glob('*.png'))),
    "recommend_stage19": True,
    "stage19_route": "Stage19-A: portfolio construction, factor decorrelation, weight optimization, OOS backtest"
}

manifest_path = STAGE18 / 'stage18_reproducibility_manifest.json'
with open(manifest_path, 'w', encoding='utf-8') as f:
    json.dump(manifest, f, indent=2, ensure_ascii=False)
log(f"Saved stage18_reproducibility_manifest.json")

# ------------------------------------------------------------------
# 4. Generate File Inventory
# ------------------------------------------------------------------
log("Generating stage18_final_file_inventory.csv...")

inventory = []

# All files in STAGE18
for f in sorted(STAGE18.rglob('*')):
    if f.is_file():
        rel = str(f.relative_to(ROOT))
        size = f.stat().st_size
        sha = sha256_file(f)
        
        # Determine file type
        suffix = f.suffix.lower()
        if suffix == '.csv':
            ftype = 'csv'
        elif suffix == '.xlsx':
            ftype = 'xlsx'
        elif suffix == '.json':
            ftype = 'json'
        elif suffix == '.md':
            ftype = 'markdown'
        elif suffix == '.png':
            ftype = 'image'
        elif suffix == '.pdf':
            ftype = 'pdf'
        elif suffix == '.txt':
            ftype = 'text'
        elif suffix == '.py':
            ftype = 'python'
        elif suffix == '.parquet':
            ftype = 'parquet'
        else:
            ftype = 'other'
        
        # Determine keep/remove and github safety
        path_str = str(f).lower()
        rel_str = rel.lower()
        
        # Default: keep
        keep = 'keep'
        keep_reason = 'Stage18 final output'
        
        # Check for intermediate/temp files
        if '__pycache__' in path_str or f.name.endswith('.tmp') or f.name.endswith('.pyc'):
            keep = 'remove'
            keep_reason = 'temporary/intermediate file'
        
        # GitHub safety
        if 'parquet' in ftype or 'data_teajoin' in rel_str:
            github_safe = 'unsafe_do_not_upload'
            github_risk = 'Original market data, too large and sensitive'
        elif any(x in path_str for x in ['d:\\', 'c:\\users\\', 'e:\\']):
            github_safe = 'needs_redaction'
            github_risk = 'Contains absolute local paths'
        elif ftype in ['text', 'markdown'] and ('log' in f.name.lower() or 'report' in f.name.lower()):
            github_safe = 'needs_redaction'
            github_risk = 'May contain absolute paths or system info'
        elif ftype in ['csv', 'xlsx']:
            # Check if contains paths
            github_safe = 'maybe_safe'
            github_risk = 'Check for path columns before upload'
        elif ftype in ['image', 'pdf']:
            github_safe = 'maybe_safe'
            github_risk = 'Visual output, generally safe'
        elif ftype == 'json' and 'manifest' in f.name.lower():
            github_safe = 'needs_redaction'
            github_risk = 'May contain absolute paths'
        elif ftype == 'python':
            github_safe = 'maybe_safe'
            github_risk = 'Source code, check for hardcoded paths'
        else:
            github_safe = 'needs_review'
            github_risk = 'Review before upload'
        
        inventory.append({
            'relative_path': rel,
            'file_type': ftype,
            'size_bytes': size,
            'sha256': sha,
            'keep_or_remove': keep,
            'reason': keep_reason,
            'github_safe': github_safe,
            'github_risk_reason': github_risk
        })

inv_df = pd.DataFrame(inventory)
inv_df.to_csv(STAGE18 / 'stage18_final_file_inventory.csv', index=False)
log(f"Saved stage18_final_file_inventory.csv ({len(inv_df)} files)")

# ------------------------------------------------------------------
# 5. Merge Execution Logs
# ------------------------------------------------------------------
log("Merging execution logs...")

log_files = [
    ('stage18_A_execution_log.txt', 'Stage18-A'),
    ('stage18_B_script_creation_log.txt', 'Stage18-B'),
    ('stage18_C_direction_fix_log.txt', 'Stage18-C'),
    ('stage18_D_execution_log.txt', 'Stage18-D'),
    ('stage18_E_diagnostic_log.txt', 'Stage18-E'),
    ('stage18_F_leaderboard_figures_log.txt', 'Stage18-F'),
    ('stage18_G_final_report_log.txt', 'Stage18-G'),
]

merged_lines = [f"# Stage18 Execution Log (Merged)\n", f"# Generated: {datetime.now().isoformat()}\n\n"]

for filename, stage_name in log_files:
    p = STAGE18 / filename
    merged_lines.append(f"\n{'='*60}\n")
    merged_lines.append(f"# {stage_name}\n")
    merged_lines.append(f"{'='*60}\n")
    if p.exists():
        try:
            content = p.read_text(encoding='utf-8')
            merged_lines.append(content)
            merged_lines.append("\n")
        except Exception as e:
            merged_lines.append(f"[ERROR reading {filename}: {e}]\n")
    else:
        merged_lines.append(f"[MISSING: {filename} not found]\n")

merged_path = STAGE18 / 'stage18_execution_log.txt'
merged_path.write_text(''.join(merged_lines), encoding='utf-8')
log(f"Saved stage18_execution_log.txt ({len(log_files)} stages merged)")

# ------------------------------------------------------------------
# 6. Cleanup
# ------------------------------------------------------------------
log("Performing cleanup...")

cleanup_log = []
cleanup_log.append(f"# Stage18 Cleanup Log\n")
cleanup_log.append(f"# Generated: {datetime.now().isoformat()}\n\n")

# Files to remove
remove_patterns = [
    '*.tmp', '*.pyc', '*.pickle', '*.feather', '*.tmp.parquet',
    'debug_*.csv', 'test_*.csv', 'temp_*.csv',
]

removed = []
kept = []

for pattern in remove_patterns:
    for f in STAGE18.glob(pattern):
        if f.is_file():
            try:
                f.unlink()
                removed.append(str(f.relative_to(ROOT)))
                cleanup_log.append(f"REMOVED: {f.name}\n")
            except Exception as e:
                cleanup_log.append(f"FAILED to remove {f.name}: {e}\n")

# Remove pycache directories
for pycache in STAGE18.rglob('__pycache__'):
    if pycache.is_dir():
        try:
            shutil.rmtree(pycache)
            removed.append(str(pycache.relative_to(ROOT)))
            cleanup_log.append(f"REMOVED: {pycache.relative_to(ROOT)}\n")
        except Exception as e:
            cleanup_log.append(f"FAILED to remove {pycache.relative_to(ROOT)}: {e}\n")

# Remove empty directories
for subdir in sorted(STAGE18.rglob('*'), reverse=True):
    if subdir.is_dir() and subdir != STAGE18 and subdir != FIGURES:
        try:
            if not any(subdir.iterdir()):
                subdir.rmdir()
                removed.append(str(subdir.relative_to(ROOT)))
                cleanup_log.append(f"REMOVED empty dir: {subdir.relative_to(ROOT)}\n")
        except Exception:
            pass

cleanup_log.append(f"\n# Kept Files\n")
for f in sorted(STAGE18.rglob('*')):
    if f.is_file():
        cleanup_log.append(f"KEPT: {f.relative_to(ROOT)}\n")

cleanup_path = STAGE18 / 'stage18_cleanup_log.txt'
cleanup_path.write_text(''.join(cleanup_log), encoding='utf-8')
log(f"Saved stage18_cleanup_log.txt (removed {len(removed)} items)")

# ------------------------------------------------------------------
# 7. SHA256 Manifest for Stage18-G
# ------------------------------------------------------------------
log("Generating Stage18-G SHA256 manifest...")

g_manifest = {}
for f in [
    'stage18_summary_report.md',
    'stage18_reproducibility_manifest.json',
    'stage18_final_file_inventory.csv',
    'stage18_execution_log.txt',
    'stage18_cleanup_log.txt',
]:
    p = STAGE18 / f
    if p.exists():
        g_manifest[f] = sha256_file(p)
    else:
        g_manifest[f] = 'MISSING'

g_manifest_path = STAGE18 / 'stage18_G_sha256_manifest.json'
with open(g_manifest_path, 'w', encoding='utf-8') as f:
    json.dump(g_manifest, f, indent=2, ensure_ascii=False)
log(f"Saved stage18_G_sha256_manifest.json")

log("\n=== Stage18-G Complete ===")
print(f"\nStage18-G completed. Summary:")
print(f"  - strict_elite: {n_strict}")
print(f"  - candidate_elite: {n_candidate}")
print(f"  - rejected: {n_rejected}")
print(f"  - failed: {n_failed}")
print(f"  - charts: {len(list(FIGURES.glob('*.png')))}")
print(f"  - files removed: {len(removed)}")
