# Real Execution Summary — FULL UPDATE (2020-2024 Extension)

> Generated: 2026-06-21T03:56:43Z
> CogAlpha v0.7.0-rc1
> Run ID: teajoin_full_2020_2024_20260621_1142

---

## 1. Python Environment

| Item | Value |
|------|-------|
| Python path | `C:\Users\gk_24\AppData\Local\Programs\Python\Python310\python.exe` |
| Python version | 3.10.11 |
| pytest | Passed (0 failed, 6 skipped) |
| rc-check | 10/10 PASS |
| rc-manifest | 6/6 PASS |

---

## 2. Data Source

| Item | Value |
|------|-------|
| Primary source | Teajoin Tushare-compatible proxy |
| Data file | `data_teajoin_tushare/processed/ashare_panel_teajoin_tushare.parquet` |
| Data existence | Yes (2024); 2020-2024 extension in progress |
| Symbols | 5,433 (2024) |
| Total firm-days | 1,272,413 (2024) |
| AKShare full-market | **BLOCKED** — ProxyError on EastMoney endpoint |
| Teajoin 2024 execution | **SUCCESS** |
| 2020-2024 status | **IN_PROGRESS** |

---

## 3. DeepSeek Run Status

| Item | Value |
|------|-------|
| DEEPSEEK_API_KEY | Set (via `.env`, never printed) |
| DEEPSEEK_BASE_URL | https://api.deepseek.com |
| Provider | deepseek (real API calls) |
| Evolution status | Pending (2020-2024 data extension) |
| API caching | Enabled |

---

## 4. Baseline Comparison (2024 Teajoin Data)

| factor       |        ic |   n_dates |
|:-------------|----------:|----------:|
| momentum     | -0.013738 |       217 |
| reversal     |  0.003416 |       232 |
| volume_shock |  0.258782 |       218 |
| volatility   |  0.003069 |       217 |
| random       | -8e-05    |       238 |

**Note**: `volume_shock` IC = 0.2588 is anomalously high and requires review before publication. Random factor IC ≈ 0 confirms numerical stability.

---

## 5. Robustness Suite (2024 Teajoin Data)

| test              |        ic |   n_dates |
|:------------------|----------:|----------:|
| subperiod_2024-01 | -0.033787 |        57 |
| subperiod_2024-05 | -0.029468 |        63 |
| subperiod_2024-09 | -0.005589 |        55 |
| horizon_1d        | -0.028663 |       216 |
| horizon_5d        | -0.056116 |       212 |
| horizon_10d       | -0.070218 |       207 |
| horizon_20d       | -0.082847 |       197 |

---

## 6. Multiple Testing Control (2024 Teajoin Data)

| method             |   n_tested |   n_significant |   alpha |
|:-------------------|-----------:|----------------:|--------:|
| raw_pvalue         |        100 |               0 |    0.05 |
| benjamini_hochberg |        100 |               0 |    0.05 |
| bonferroni         |        100 |               0 |    0.05 |
| holm               |        100 |               0 |    0.05 |

---

## 7. Holdout Audit (2020-2024 Extension)

Holdout audit pending completion of evolution and elite library construction.

---

## 8. Remaining Limitations

1. **2020-2024 data extension**: The processed panel currently covers 2024 only. Historical back-extension to 2020 is in progress.
2. **Evolution**: Pending completion of the 2020-2024 data layer.
3. **Holdout audit**: Pending evolution and elite library.
4. **Industry/size neutralization**: Code scaffolds exist but not yet executed on full-market data.
5. **Transaction costs**: Not yet implemented.
6. **PBO / Deflated Sharpe**: Not yet implemented.
7. **AKShare**: Permanently blocked in current environment.

---

## 9. Paper Submission Readiness

**Current status: NOT ready for top-tier journal submission.**

The 2020-2024 extension is in progress. The 2024-only Teajoin execution demonstrates that the pipeline can handle full-market cross-sections, but the full 5-year backtest and out-of-sample holdout are required before submission.

---

## Safety Checklist

- [x] No real API key printed in any output
- [x] `.env` not tracked by Git
- [x] No holdout feedback to evolution
- [x] Contamination guard implemented
- [x] No investment advice in any report
- [x] No stable alpha claims
- [x] No causal claims from engineering validation
- [x] All results labeled with evidence level

---

*End of Real Execution Summary*