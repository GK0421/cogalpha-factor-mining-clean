# CogAlpha 因子挖掘项目结构

**项目路径**: D:\workspace\cogalpha-factor-mining-clean
**最后更新**: 2026-06-22
**项目用途**: A股量化因子自动挖掘、评估、筛选流水线

---

## 一、目录结构说明

```
D:\workspace\cogalpha-factor-mining-clean
│
├─ .env                          # ⚠️ 环境变量/API keys（禁止泄露）
├─ .gitignore                    # Git忽略配置
├─ pyproject.toml                # 项目构建配置
├─ progress.json                 # 🟢 当前项目进度状态
├─ VERSION                       # 版本号
├─ README.md                     # 项目说明
├─ CHANGELOG.md                  # 变更日志
│
├─ src/cogalpha/                 # 📦 核心包代码
│  ├─ agents/                    #    Agent管理（注册、提示、渲染）
│  ├─ cli/                       #    CLI入口（evolve, evaluate, holdout, paper）
│  ├─ cli.py                     #    CLI主入口
│  ├─ config.py                  #    配置加载
│  ├─ data/                      #    数据加载（AKShare, TeaJoin, 面板schema）
│  ├─ evaluation/                #    因子评估（IC、分组收益、中性化）
│  ├─ evolution/                 #    因子演化（遗传算法核心）
│  ├─ experiments/               #    实验管理（manifest, cache, runner）
│  ├─ factors/                   #    因子定义（解析、库、质量检查）
│  ├─ holdout/                   #    样本外验证（防污染、冻结库）
│  ├─ llm/                       #    LLM接口（OpenAI, cache, mock）
│  ├─ reporting/                 #    报告生成（因子卡片、模型卡、方法论）
│  └─ reports/                   #    报告输出（审计、holdout报告）
│
├─ scripts_local/                # 🔧 本地执行脚本
│  ├─ download_qfq_teajoin_tushare_stage17.py  # 🟢 Stage17 QFQ下载
│  ├─ download_qfq_teajoin_tushare.py          # 原始QFQ下载
│  ├─ download_full_ashare_teajoin_tushare.py  # TeaJoin全市场下载
│  ├─ download_daily_only.py                   # 仅日线下载
│  ├─ download_basic_only.py                   # 仅基础数据下载
│  ├─ evolution_stage17_factor_repair.py       # Stage17因子修复
│  ├─ audit_volume_shock_stage17.py            # 量价冲击审计
│  ├─ baseline_excluding_volume_shock_stage17.py # 基线计算
│  ├─ holdout_audit_all_candidates_stage17.py  # Holdout审计
│  ├─ stage17_inverted_candidate_search.py     # 反选因子搜索
│  ├─ stage17_inverted_holdout_from_leaderboard.py # 反选Holdout
│  ├─ build_stage17_prompt.py                  # Prompt构建
│  ├─ inspect_panel_columns_stage17.py         # 面板列检查
│  ├─ run_multiple_testing_stage17.py          # 多重检验
│  ├─ evaluate_complex_stage17_repair.py       # 复杂因子评估
│  ├─ fast_evaluate_stage17.py                 # 快速因子评估
│  ├─ run_security_scan_stage17.py             # 安全检查
│  ├─ ... (更多脚本)
│
├─ tests/                        # 🧪 单元测试 (pytest)
│
├─ configs/                      # ⚙️ 配置文件
│  ├─ data_source.teajoin_tushare_2020_2024.yaml  # 数据源配置
│  ├─ deepseek.*.yaml            # DeepSeek LLM配置
│  ├─ holdout_audit.example.yaml # Holdout审计配置
│  ├─ paper_report.example.yaml # 论文报告配置
│  ├─ rc_full_pipeline.example.yaml # 完整流水线配置
│  └─ real_data.*.yaml          # 真实数据配置
│
├─ data/                         # 📊 主数据目录
│  ├─ ashare_daily.parquet       #    A股日线
│  ├─ ashare_daily_full.parquet  #    完整日线
│  ├─ ashare_daily_teajoin.parquet # TeaJoin日线
│  └─ synthetic_ohlcv.parquet    #    合成OHLCV
│
├─ data_akshare/                 # 📊 AKShare数据
│  ├─ raw/spot/                  #    股票池
│  ├─ logs/                      #    下载日志
│  └─ metadata/                  #    下载清单
│
├─ data_teajoin_tushare/         # 📊 TeaJoin/Tushare数据（主要）
│  ├─ raw/                       #    原始CSV
│  │  ├─ daily/                  #      个股日K (~2000 stocks)
│  │  ├─ daily_basic/            #      个股基本面 (~2000 stocks)
│  │  ├─ daily_by_trade_date/    #      按交易日 (~1200 dates)
│  │  ├─ daily_basic_by_trade_date/ #  按交易日基本面
│  │  ├─ pro_bar_qfq/            #      QFQ数据（旧, 32 stocks）
│  │  ├─ pro_bar_qfq_2020_2024/  #      QFQ数据（Stage17, 3539 stocks）
│  │  ├─ stock_basic/            #      股票基本信息
│  │  └─ trade_cal/              #      交易日历
│  ├─ processed/                 #    处理后parquet (7个, ~1.85 GB)
│  ├─ logs/                      #    下载日志/清单
│  └─ metadata/                  #    下载清单
│
├─ results/                      # 🏆 结果目录
│  ├─ baselines/                 #    基线结果
│  ├─ cache/                     #    结果缓存 (hash JSON)
│  ├─ experiments/               #    实验运行结果 (12个run)
│  ├─ final_factor_library/      #    最终因子库
│  ├─ multiple_testing/          #    多重检验结果
│  └─ robustness/                #    鲁棒性检验结果
│
├─ runs/                         # 🔄 运行记录
│  ├─ teajoin_full_2020_2024_20260621_1142/      # 全量TeaJoin运行
│  └─ teajoin_stage17_factor_repair_20260621_1205/ # Stage17因子修复
│
├─ outputs/                      # 📤 输出
│  ├─ evolution/run_42/          #    ️ 演化运行
│  ├─ holdout_audit/             #    Holdout审计 (3次)
│  ├─ paper_reporting/           #    论文报告测试
│  ├─ rc_check/                  #    RC检查
│  └─ rc_manifest/               #    Manifest
│
├─ reports/                      # 📋 原有报告目录
│  ├─ akshare_diagnosis/         #    AKShare诊断
│  ├─ blockers/                  #    阻塞项报告
│  ├─ data_quality/              #    数据质量
│  ├─ multiple_testing/          #    (空)
│  ├─ security/                  #    安全扫描
│  └─ teajoin_diagnosis/         #    TeaJoin诊断
│
├─ reports_local/                # 📋 本地报告（新建标准化目录）
│  ├─ audits/                    #    审计报告
│  ├─ progress/                  #    进度报告
│  ├─ validation/                #    验证报告
│  └─ final/                     #    最终报告
│
├─ logs_local/                   # 📝 本地日志（新建标准化目录）
│  ├─ active/                    #    活跃日志
│  ├─ archive/                   #    归档日志
│  └─ crash/                     #    崩溃日志
│
├─ 00_project_control/           # 🎛️ 项目控制
│  ├─ inventory/                 #    文件清单
│  ├─ audit_logs/               #    审计日志
│  ├─ rollback/                  #    回滚表+脚本
│  └─ runbooks/                  #    运行手册
│
├─ prompts/                      # 💬 Agent提示模板 (.j2)
├─ paper_project/                # 📄 论文项目
│  ├─ appendix/                  #    附录 (A-E)
│  └─ figures/                   #    图表 (1-5)
├─ docs/                         # 📚 文档
├─ figures/                      # 📈 图表
├─ tables/                       # 📊 表格
├─ archive/                      # 🗄️ 归档
│  └─ stage16_teajoin_2020_2024_before_factor_repair_20260621_1205/ # Stage16备份
├─ examples/                     # 示例
└─ sample_data/                  # 示例数据
```

---

## 二、核心脚本说明

### 下载类（按执行顺序）

| 脚本 | 用途 | 参数 |
|------|------|------|
| `download_qfq_teajoin_tushare_stage17.py` | 🟢 **Stage17 QFQ复权下载** | `--start-date YYYYMMDD --end-date YYYYMMDD --max-workers 3 --resume` |
| `download_full_ashare_teajoin_tushare.py` | TeaJoin全市场数据下载 | |
| `download_basic_only.py` | 仅下载日线基础数据 | |
| `download_daily_only.py` | 仅下载日K数据 | |

### 因子挖掘类

| 脚本 | 用途 |
|------|------|
| `evolution_stage17_factor_repair.py` | Stage17因子生成与修复 |
| `run_multiple_testing_stage17.py` | 多重检验 |
| `baseline_excluding_volume_shock_stage17.py` | 基线计算（排除量价冲击） |
| `holdout_audit_all_candidates_stage17.py` | Holdout审计 |
| `fast_evaluate_stage17.py` | 快速因子评估 |
| `evaluate_complex_stage17_repair.py` | 复杂因子评估修复 |

### 检查/报告类

| 脚本 | 用途 |
|------|------|
| `build_stage17_prompt.py` | 构建Stage17 LLM prompt |
| `inspect_panel_columns_stage17.py` | 检查面板数据列 |
| `update_final_reports_teajoin_2020_2024.py` | 更新最终报告 |

---

## 三、核心数据文件

| 数据 | 路径 | 重要性 |
|------|------|--------|
| QFQ Manifest | `data_teajoin_tushare/logs/qfq_stage17_manifest.json` | 🟢 下载进度 |
| QFQ Partial Parquet | `data_teajoin_tushare/processed/ashare_daily_qfq_2020_2024_partial.parquet` | 🟡 部分合并 |
| 面板数据 | `data_teajoin_tushare/processed/ashare_panel_teajoin_tushare_2020_2024.parquet` | 🟢 完整面板 |
| TeaJoin合并 | `data_teajoin_tushare/processed/ashare_daily_teajoin_2020_2024.parquet` | 🟢 合并数据 |
| 因子度量 | `results/final_factor_library/factor_metrics.csv` | 🟢 最终因子 |
| 基线结果 | `results/baselines/baseline_ex_volume_shock_stage17_2020_2024.csv` | 🟢 基线 |

---

## 四、当前Stage状态

**当前阶段: Stage17 - QFQ复权数据下载**

```
progress.json 状态:
  ✅ 已完成:
    - B: 评估剩余复杂因子
    - C: 筛选候选和严格精英
    - D: Holdout审计候选精英
    - E验证: 3+个Holdout通过的因子（in-sample sign-normalized candidates）
    - F: 重新计算基线（排除volume_shock）
    - G: 更新最终报告
  ❌ 失败/阻塞:
    - A blocker: QFQ仅159/5531只股票，目标>3000
    - E blocker: 之前仅1个Holdout通过因子（已通过反选解决）
  🔄 待处理:
    - A: QFQ下载 (159/5531, 2.9%)
```

---

## 五、如何继续QFQ下载

### 1. 检查当前状态
```
python scripts_local/inspect_panel_columns_stage17.py
```

### 2. 检查QFQ Manifest
检查 `data_teajoin_tushare/logs/qfq_stage17_manifest.json` 的条目数和完成数。

### 3. 恢复下载（先修复脚本bug）
当前 `download_qfq_teajoin_tushare_stage17.py` 第117行有bug：
```python
# _update_run_state 中 state["qfq_status"] 是字符串不是字典
# 需要修复为:
if not isinstance(state.get("qfq_status"), dict):
    state["qfq_status"] = {}
state["qfq_status"].update(kwargs)
```

### 4. 执行恢复下载
```
python scripts_local/download_qfq_teajoin_tushare_stage17.py --start-date 20200101 --end-date 20241231 --max-workers 3 --sleep-min 1.0 --sleep-max 3.5 --retry 5 --resume
```

---

## 六、如何进入合并阶段

当 QFQ 下载完成后（目标 >3000 stocks, >5,000,000 firm-days）：

1. 合并QFQ parquet
2. 验证日期范围 2020-01-02 到 2024-12-31
3. 运行因子矩阵构建
4. 进入 baseline / elite / holdout 流水线

---

## 七、运行测试
```
# 轻量运行
python -m pytest tests -q

# 完整运行
python -m pytest
```

---

## 八、不能删除的目录

| 目录 | 原因 |
|------|------|
| `src/` | 核心源码 |
| `scripts_local/` | 执行脚本 |
| `data/`, `data_akshare/`, `data_teajoin_tushare/` | 原始数据+处理数据 |
| `configs/` | 配置（含API引用） |
| `results/` | 最终结果 |
| `runs/` | 运行记录 |
| `outputs/` | 输出 |
| `.env` | API Keys |
| `progress.json` | 进度状态 |
| `data_teajoin_tushare/logs/qfq_stage17_manifest.json` | 下载进度清单 |
