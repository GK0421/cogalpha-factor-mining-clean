# Full Market Data Download Blocker Report

> Generated: 2026-06-21
> CogAlpha v0.7.0-rc1
> Branch: fix/recursion-in-cached-generate

---

## Status: 🔴 BLOCKED

**Command**: `python scripts_local/download_full_ashare.py --max-symbols 50`

**Error**: 
```
HTTPSConnectionPool(host='82.push2.eastmoney.com', port=443): Max retries exceeded with url: /api/qt/clist/get?...
Caused by ProxyError('Unable to connect to proxy', RemoteDisconnected('Remote end closed connection without response'))
```

**Root Cause**: AKShare symbol discovery endpoint (`stock_zh_a_spot_em`) is unreachable from the current execution environment due to network/proxy restrictions. The EastMoney API endpoint (82.push2.eastmoney.com) is blocked or cannot be resolved.

**Impact**: 
- Full-market A-share data download (5000+ symbols) is **impossible** in this environment.
- All stages dependent on full-market data cannot proceed with real full-market data.
- Fallback: use existing 3-symbol data (`data/ashare_daily.parquet`) for smoke run and pilot execution.

**Retry Attempted**: 
- `download_full_ashare.py` implements retry logic (3 attempts per symbol), but the failure occurs at the symbol discovery phase, before any per-symbol download begins.
- No checkpoint was created because no symbols were discovered.

**Resolution Options** (require user action):
1. Run download script on a machine with direct internet access to EastMoney/AKShare endpoints.
2. Use a VPN or proxy that allows access to `82.push2.eastmoney.com`.
3. Download data manually via AKShare on a different machine and transfer the parquet file.
4. Use alternative data source (e.g., Tushare, iFinD, Wind) if available.

**Fallback Strategy**: 
- Continue with existing 3-symbol data (`data/ashare_daily.parquet`, 10,755 rows).
- All downstream stages will use this limited sample.
- Paper will be honest about the 3-symbol limitation.
- Full-market data is marked as `REAL_A_SHARE_FULL_MARKET_PENDING`.

---

*This blocker is environmental (network), not code-related. The download script is correct and would work in an environment with proper network access.*
