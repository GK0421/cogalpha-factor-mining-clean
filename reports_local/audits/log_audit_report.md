# 日志审计报告

**项目**: D:\workspace\cogalpha-factor-mining-clean
**审计时间**: 2026-06-22 07:40 (Asia/Shanghai)

---

## 一、日志文件总览

| 指标 | 数值 |
|------|------|
| 总日志文件数 | 21 |
| 最近7天活跃日志 | 21 (全部) |
| 历史日志 | 0 |

## 二、日志分类明细

### 2.1 应用程序日志 (.log) - 10个

| 文件 | 大小 | 活跃 | 内容 |
|------|------|------|------|
| `data_teajoin_tushare/logs/extend_daily_2020_2024.log` | 34 KB | ✅ | 扩展日K下载日志 |
| `data_teajoin_tushare/logs/qfq_stage17_bg.log` | 749 B | ✅ | QFQ后台进程日志（含崩溃） |
| `runs/teajoin_full_.../logs/evolution_build_library.log` | 534 B | ✅ | 因子库构建日志 |
| `runs/teajoin_full_.../logs/evolution_evaluate.log` | 13 KB | ✅ | 因子评估日志 |
| `runs/teajoin_full_.../logs/evolution_generate.log` | 16 KB | ✅ | 因子生成日志 |
| `runs/teajoin_full_.../logs/evolution_main.log` | 3.1 KB | ✅ | 主流程日志 |
| `runs/teajoin_full_.../logs/evolution_static_check.log` | 7.5 KB | ✅ | 静态检查日志 |
| `runs/teajoin_stage17_.../logs/evolution_evaluate.log` | 31 KB | ✅ | Stage17评估日志 |
| `runs/teajoin_stage17_.../logs/evolution_generate.log` | 13 KB | ✅ | Stage17生成日志 |
| `runs/teajoin_stage17_.../logs/evolution_static_check.log` | 11 KB | ✅ | Stage17静态检查日志 |

### 2.2 CSV格式下载日志 - 11个

| 文件 | 大小 | 内容 |
|------|------|------|
| `data_akshare/logs/download_failed.csv` | 13 KB | AKShare下载失败记录 |
| `data_akshare/logs/download_success.csv` | 51 B | AKShare下载成功记录 |
| `data_akshare/logs/retry_log.csv` | 27 B | 重试日志 |
| `data_teajoin_tushare/logs/download_success.csv` | 1.9 KB | Tushare下载成功记录 |
| `data_teajoin_tushare/logs/qfq_stage17_cooldown.csv` | 16 KB | 限流冷却记录(375 stocks) |
| `data_teajoin_tushare/logs/qfq_stage17_failed.csv` | 4.0 KB | 下载失败记录(64 stocks) |
| `data_teajoin_tushare/logs/qfq_stage17_success.csv` | 193 KB | 下载成功记录(3,433 rows) |
| `data_teajoin_tushare/logs/download_failed.csv` | 0 B | 空文件 |
| `data_teajoin_tushare/logs/cooldown_events.csv` | 0 B | 空文件 |
| `data_teajoin_tushare/logs/empty_symbols.csv` | 0 B | 空文件 |
| `data_teajoin_tushare/logs/permission_blocked.csv` | 0 B | 空文件 |

## 三、崩溃/异常日志分析

### 关键崩溃记录
`qfq_stage17_bg.log` 显示：
```
2026-06-21 20:47:41 [INFO] Teajoin proxy confirmed: https://teajoin.com
2026-06-21 20:47:41 [INFO] Fetching stock_basic list ...
2026-06-21 20:47:43 [INFO] Total stocks to process: 5531
Traceback (most recent call last):
  File "...download_qfq_teajoin_tushare_stage17.py", line 402, in <module>
    main()
  File "...download_qfq_teajoin_tushare_stage17.py", line 236, in main
    _update_run_state(
  File "...download_qfq_teajoin_tushare_stage17.py", line 117, in _update_run_state
    state["qfq_status"].update(kwargs)
AttributeError: 'str' object has no attribute 'update'
```

**根因**: `download_qfq_teajoin_tushare_stage17.py` 第117行 `_update_run_state()` 函数中，
`state["qfq_status"]` 是一个字符串而非字典，调用 `.update()` 失败。

**影响**: 下载脚本在启动后立即崩溃，导致仅有少量QFQ数据下载成功(159/5531)。

## 四、日志处理建议

| 日志 | 建议 | 理由 |
|------|------|------|
| 所有.log文件 | 保留原位置 | 均为最近7天活跃日志 |
| data_teajoin_tushare/logs/* | 保留原位置 | 下载进度关键数据 |
| 空CSV日志 | 保留 | 下载系统初始化占位文件 |
| runs/.../logs/* | 保留原位置 | 运行记录路径依赖 |
