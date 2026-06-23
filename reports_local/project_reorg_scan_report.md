# 项目只读扫描报告

**项目路径**: D:\workspace\cogalpha-factor-mining-clean
**扫描时间**: 2026-06-22 07:30 (Asia/Shanghai)
**扫描模式**: 只读，未做任何修改

## 1. 项目根目录一级结构

```
├─ .env                    # 环境变量（含API key）
├─ .git/                   # Git仓库
├─ .github/                # GitHub配置
├─ .gitignore
├─ .pytest_cache/
├─ archive/                # 已有归档（stage16备份）
├─ configs/               # 配置文件（10个yaml）
├─ data/                  # 主数据目录
├─ data_akshare/          # AKShare数据
├─ data_teajoin_tushare/  # TeaJoin/Tushare数据（主要数据源）
├─ docs/                  # 文档
├─ examples/              # 示例脚本
├─ figures/               # 图表
├─ outputs/               # 输出（holdout, evolution, paper, rc）
├─ paper_project/         # 论文项目
├─ prompts/               # Agent提示模板
├─ progress.json          # 进度文件
├─ pyproject.toml
├─ reports/               # 报告目录（akshare, blocker, security等）
├─ results/               # 结果目录（baselines, experiments, cache）
├─ runs/                  # 运行目录（2个run）
├─ sample_data/           # 示例数据
├─ scripts_local/         # 本地脚本（43个py）
├─ src/                   # 核心源码包
├─ srccogalphaholdout/    # 空目录
├─ tables/                # 表格
├─ tests/                 # 测试
├─ CHANGELOG.md
├─ README.md
├─ VERSION
├─ config.example.yaml
└─ 多个FINAL_REPORT文件
```

## 2. 文件统计

| 类型 | 数量 |
|------|------|
| Python脚本 (.py) | 221 |
| Jupyter Notebook (.ipynb) | 0 |
| CSV | 5,674 |
| Parquet | 13 |
| JSON | 142 |
| YAML | 12 |
| TXT | 6 |
| LOG | 10 |
| Markdown (.md) | 149 |
| 总计 | ~6,508 |

## 3. 大文件 (>50MB)

| 文件 | 大小 |
|------|------|
| archive/.../ashare_panel_teajoin_tushare_2020_2024.parquet | 395 MB |
| data_teajoin_tushare/processed/ashare_daily_teajoin_2020_2024.parquet | 494 MB |
| data_teajoin_tushare/processed/ashare_panel_teajoin_tushare_2020_2024.parquet | 395 MB |
| data_teajoin_tushare/processed/ashare_daily_raw_2020_2024.parquet | 160 MB |
| data_teajoin_tushare/processed/ashare_panel_teajoin_tushare.parquet | 92 MB |
| data_teajoin_tushare/processed/ashare_daily_basic_2020_2024.parquet | 258 MB |
| data_teajoin_tushare/processed/ashare_daily_basic.parquet | 60 MB |

## 4. 最近48小时修改文件

约6,379个文件在最近48小时内被修改（几乎全部项目文件），表明项目近期处于活跃开发阶段。

## 5. Manifest文件

| 文件 | 大小 |
|------|------|
| data_akshare/metadata/download_manifest.json | 299 B |
| data_teajoin_tushare/metadata/download_manifest.json | 330 B |
| data_teajoin_tushare/logs/qfq_stage17_manifest.json | 402 KB (3,536 entries) |
| data_teajoin_tushare/logs/extend_daily_2020_2024_manifest.json | 32 KB |
| archive/.../archive_manifest.json | 240 B |
| outputs/rc_manifest/manifest.json | 1.4 KB |
| results/experiments/*/manifest.json | 12个 (各~450B) |
| outputs/holdout_audit/*/frozen_factor_library_manifest.json | 3个 |

## 6. Stage17 / QFQ 相关文件

### 下载状态
- **Manifest条目**: 3,536只股票
- **已完成(legacy_done)**: 159只股票
- **Success CSV**: 3,433行
- **Failed CSV**: 64只股票
- **Cooldown**: 375只股票
- **QFQ raw CSV**: 3,539个 (pro_bar_qfq_2020_2024目录)
- **QFQ partial parquet**: 3.5 MB (ashare_daily_qfq_2020_2024_partial.parquet)

### 相关脚本
- `scripts_local/download_qfq_teajoin_tushare.py` - 原始QFQ下载脚本
- `scripts_local/download_qfq_teajoin_tushare_stage17.py` - Stage17 QFQ下载脚本（最新）
- `scripts_local/build_stage17_prompt.py` - 构建Stage17 prompt
- `scripts_local/evolution_stage17_factor_repair.py` - Stage17因子修复
- `scripts_local/audit_volume_shock_stage17.py` - 审计
- `scripts_local/baseline_excluding_volume_shock_stage17.py` - 基线
- `scripts_local/holdout_audit_all_candidates_stage17.py` - Holdout
- `scripts_local/stage17_inverted_candidate_search.py` - 反选
- `scripts_local/stage17_inverted_holdout_from_leaderboard.py` - Holdout from leaderboard
- 等共15个stage17相关脚本

### 后台进程状态
- `qfq_stage17_bg.log` 显示最近一次运行在2026-06-21 20:47启动
- 错误: `AttributeError: 'str' object has no attribute 'update'` - 脚本代码bug

## 7. 数据目录概览

| 数据路径 | 内容 |
|----------|------|
| data/ | 4个parquet (主数据) |
| data_akshare/raw/ | spot/stock_pool.XXX |
| data_akshare/logs/ | 3个CSV日志 |
| data_teajoin_tushare/raw/daily/ | ~2,000个股日K CSV |
| data_teajoin_tushare/raw/daily_basic/ | ~2,000个股基础CSV |
| data_teajoin_tushare/raw/daily_by_trade_date/ | ~1,200个交易日CSV |
| data_teajoin_tushare/raw/daily_basic_by_trade_date/ | ~1,200个交易日CSV |
| data_teajoin_tushare/raw/pro_bar_qfq/ | 32个QFQ CSV |
| data_teajoin_tushare/raw/pro_bar_qfq_2020_2024/ | 3,539个QFQ CSV |
| data_teajoin_tushare/raw/stock_basic/ | 1个stock_basic CSV |
| data_teajoin_tushare/raw/trade_cal/ | 交易日历 |
| data_teajoin_tushare/processed/ | 7个parquet (396MB~494MB) |

## 8. 结果目录

| 路径 | 文件数 | 内容 |
|------|--------|------|
| results/baselines/ | 6 | baseline结果CSV/MD/PNG |
| results/cache/ | 22 | hash缓存JSON |
| results/experiments/ | 12个run | 各含data_quality、factor_audit、manifest等 |
| results/final_factor_library/ | 2 | factor_metrics.csv, factor_report.md |
| results/multiple_testing/ | 4 | MT结果 |
| results/robustness/ | 5 | 鲁棒性结果 |

## 9. 疑似临时文件

- **.pyc文件**: 206个（分布在 `__pycache__` 目录下）
- **空CSV文件**: 4个（cooldown_events.csv, download_failed.csv, empty_symbols.csv, permission_blocked.csv）
- **5字节CSV文件**: 36个（daily_by_trade_date和daily_basic_by_trade_date下的异常数据）

## 10. 空目录

- data/metadata/
- data_akshare/processed/
- data_akshare/raw/hist/
- reports/multiple_testing/
- runs/.../figures/, holdout/, queues/, reports/, tables/
- runs/.../data_audit/, qfq/, reports/, robustness/
- src/cogalpha/cli/evolve/
- srccogalphaholdout/

## 11. Git状态

16个未跟踪/修改的文件：
- 修改4个: .gitignore, src/cogalpha/cli/__init__.py, src/cogalpha/experiments/runner.py, tests/test_holdout_cli_synthetic.py
- 未跟踪12个: configs/, data_akshare/, data_teajoin_tushare/, figures/, reports/, tables/, progress.json等
