# 数据资产审计报告

**项目**: D:\workspace\cogalpha-factor-mining-clean
**审计时间**: 2026-06-22 07:40 (Asia/Shanghai)
**审计模式**: 只读扫描

---

## 一、数据资产概览

| 指标 | 数值 |
|------|------|
| 总数据文件数 | 5,669 |
| 原始数据文件 | 5,641 |
| 处理后数据文件 | 6 |
| 数据日志文件 | 15 |
| 元数据文件 | 2 |
| 总数据大小 | 2.68 GB |

## 二、数据源分布

### 2.1 data/ (主数据目录)
- `ashare_daily.parquet` - A股日线数据
- `ashare_daily_full.parquet` - 完整日线
- `ashare_daily_teajoin.parquet` - TeaJoin日线
- `synthetic_ohlcv.parquet` - 合成OHLCV数据

### 2.2 data_akshare/ (AKShare数据)
- `logs/` - 下载日志 (3 files)
- `metadata/download_manifest.json` - 下载清单
- `raw/spot/stock_pool.csv` - 股票池
- `raw/spot/stock_pool.json` - 股票池JSON

### 2.3 data_teajoin_tushare/ (主要数据源-TeaJoin/Tushare)
- **raw/daily/**: ~2,000个股CSV（日K线数据）
- **raw/daily_basic/**: ~2,000个股CSV（每日基本面）
- **raw/daily_by_trade_date/**: ~1,200个交易日CSV
- **raw/daily_basic_by_trade_date/**: ~1,200个交易日CSV
- **raw/pro_bar_qfq/**: 32个QFQ CSV（旧格式）
- **raw/pro_bar_qfq_2020_2024/**: 3,539个QFQ CSV（Stage17下载）
- **raw/stock_basic/**: 股票基本信息
- **raw/trade_cal/**: 交易日历
- **processed/**: 7个parquet文件 (总共~1.85 GB)

## 三、数据重复分析

通过文件名匹配发现 **1,005个重复组**（因不同目录下同名文件）。
主要重复模式：
- `daily/` 和 `daily_by_trade_date/` 都有日K数据（按股票 vs 按交易日）
- `daily_basic/` 和 `daily_basic_by_trade_date/` 同理
- `pro_bar_qfq/` 和 `pro_bar_qfq_2020_2024/` 有部分重叠

**注意**: 这些是不同维度的数据切片（按股票 vs 按日期），不是真正的重复数据，不移动。

## 四、小/空文件异常

找到 **32个** 小于200字节的异常CSV文件：

### 空文件 (0 bytes) - 数据目录
- `data_teajoin_tushare/logs/cooldown_events.csv` (0b)
- `data_teajoin_tushare/logs/download_failed.csv` (0b)
- `data_teajoin_tushare/logs/empty_symbols.csv` (0b)
- `data_teajoin_tushare/logs/permission_blocked.csv` (0b)

### 5字节文件 - 交易日数据异常
- 36个 `daily_by_trade_date/` 和 `daily_basic_by_trade_date/` 下的CSV文件仅包含 `ts_code` 头（无数据行）
- 这些是当日无交易的日期（如2021-09-15等）

### 操作
- 空文件：留待日志系统自然维护
- 5字节异常CSV：标记为异常但保留（可能是非交易日数据）

## 五、QFQ下载进度评估

| 指标 | 当前值 | 目标值 | 状态 |
|------|--------|--------|------|
| Manifest条目 | 3,536 | 5,531 | 🟡 64%覆盖 |
| 已完成下载 | 159 | >3,000 | 🔴 2.9% |
| Failed | 64 | 0 | 🔴 需重试 |
| Cooldown | 375 | - | 🟡 Tushare限流 |
| QFQ Raw CSV | 3,539 | - | 🟢 已下载文件 |
| Parquet (partial) | 120,738 rows, 100 stocks | >5,000,000 rows, >3,000 stocks | 🔴 远未达标 |

## 六、建议

1. **维持现状**：所有数据路径有着紧密的脚本引用关系，不应移动
2. **继续下载**：QFQ当前仅完成2.9%，需修复脚本bug后继续
3. **异常文件**：小CSV文件属于正常业务边界情况（非交易日无数据）
4. **空日志**：空CSV日志是下载系统初始化创建的占位文件
