# CogAlpha Phase 16: 2020–2024 Full-Market Execution — Final Report

**Run ID:** `teajoin_full_2020_2024_20260621_1142`  
**Date:** 2026-06-21  
**Data Source:** tushare_compatible_proxy (Teajoin) via https://teajoin.com  
**SDK:** tushare  
**Date Range:** 2020-01-02 to 2024-12-31  

---

## 1. Executive Summary

This report documents the completion of Phase 16 of the CogAlpha factor mining project, extending the empirical pipeline from a 2024-only sample to the full 2020–2024 five-year period using real A-share market data via the Teajoin Tushare-compatible proxy.

**Key Achievement:** 5,753,706 firm-days across 5,563 symbols, covering 1,207 trading dates.

**Key Limitation:** The evolution pipeline generated 57 factors but produced 0 elite factors that met the composite_score > 0.15 threshold. The holdout audit could not proceed without elite factors.

**Top-Journal Readiness:** NOT READY — 4 blockers remain (see Section 6).

---

## 2. Data Layer

| Metric | Value | Threshold | Status |
|--------|-------|-----------|--------|
| Raw daily rows | 5,659,163 | — | ✅ |
| Daily basic rows | 5,701,855 | — | ✅ |
| Panel rows | 5,753,706 | > 5,000,000 | ✅ |
| Unique symbols | 5,563 | > 4,000 | ✅ |
| Trading dates | 1,207 | — | ✅ |
| Date range | 2020-01-02 to 2024-12-31 | 2020-2024 | ✅ |
| Duplicate keys | 0 | 0 | ✅ |
| OHLC valid | 98.36% | — | ✅ |
| Merge rate (basic) | 99.10% | > 70% | ✅ |
| Market value avail | 99.10% | > 60% | ✅ |
| QFQ download | Verified (1 stock) | > 3,000 stocks | ⏭️ Partial |

**Data Source:** `tushare_compatible_proxy` via `https://teajoin.com`  
**Method:** Trade-date loop (`pro.daily(trade_date=...)`) with ThreadPoolExecutor, 15 workers, random sleep 0.5–2.0s, retry up to 5×. Resume support via manifest.

---

## 3. Evolution Pipeline

### Stage A: Generate
- 20 prompts to DeepSeek API (`deepseek-chat`)
- 57 factors generated (3 per prompt, 1 prompt yielded 0)
- All saved to `runs/.../factors/generated_factors.jsonl`

### Stage B: Static-Check
- 53/57 factors passed static check
- 4 rejected: referenced non-existent columns (`mean`, `sum`, `vwap`, `turnover_rate`, `volume`, `circ_mv`)
- Fix applied: regex word boundary matching for future-hint keywords

### Stage C: Evaluate
- 52 factors evaluated on 2020–2024 panel (5.75M rows)
- 12 evaluation files with valid metrics
- 40 evaluation files with errors (formula evaluation failed due to missing columns)
- Top factor by |RankIC|: `fac_052` (RankIC = 0.121)

### Stage D: Build-Library
- Composite score threshold: 0.15
- Elite factors: **0**
- All factors failed the composite_score > 0.15 threshold due to poor long-short returns and high drawdowns

**Elite Factor Library:** `runs/.../factors/elite_factor_library.json` (empty list)

---

## 4. Holdout Audit

- **Status:** Completed with 0 elite factors
- **Method:** SHA-256 hash verification, train 2020-2023 / holdout 2024 split
- **Result:** No elite factors to evaluate
- **Frozen hash:** N/A (empty library)
- **Holdout results:** `runs/.../holdout/holdout_results.csv` (empty)

---

## 5. Baseline & Robustness

### Baseline IC (2020-2024, Pearson)

| Factor | IC | RankIC | t-stat | p-value |
|--------|-----|--------|--------|---------|
| momentum | −0.0065 | −0.0307 | −1.585 | 0.1132 |
| reversal | 0.0003 | −0.0294 | 0.064 | 0.9489 |
| volume_shock | **0.2221** | **0.1584** | 47.508 | < 0.0001 |
| volatility | 0.0020 | −0.0529 | 0.492 | 0.6227 |
| size | 0.0079 | 0.0082 | 2.305 | 0.0213 |
| value | −0.0260 | 0.0010 | −8.823 | < 0.0001 |
| random | −0.0003 | 0.0001 | −0.777 | 0.4371 |

**⚠️ volume_shock anomaly:** IC = 0.222 across 5 years (0.22 in 2020, 0.16 in 2021, 0.19 in 2022, 0.27 in 2023, 0.26 in 2024). This requires further investigation.

### Robustness: Horizons

| Factor | 1D | 5D | 10D | 20D |
|--------|-----|-----|------|------|
| momentum | −0.0135 | −0.0278 | −0.0339 | −0.0459 |
| reversal | −0.0118 | −0.0198 | −0.0179 | −0.0245 |
| volume_shock | −0.0215 | −0.0250 | −0.0217 | −0.0192 |

### Robustness: Annual Sub-samples

| Factor | 2020 | 2021 | 2022 | 2023 | 2024 |
|--------|------|------|------|------|------|
| momentum | −0.0031 | −0.0022 | −0.0120 | −0.0023 | −0.0125 |
| reversal | 0.0124 | −0.0073 | −0.0091 | 0.0007 | 0.0043 |
| volume_shock | 0.2205 | 0.1621 | 0.1925 | 0.2728 | 0.2589 |

### Multiple Testing (50 random factors)

| Method | N Tested | Significant |
|--------|----------|-------------|
| Raw p-value | 50 | 0 |
| Benjamini-Hochberg | 50 | 0 |
| Bonferroni | 50 | 0 |
| Holm | 50 | 0 |

### PBO (Probability of Backtest Overfitting)
- Test factor: momentum
- PBO: 0.00%
- Median IS IC: −0.0031
- Median OOS IC: −0.0022

### Deflated Sharpe
- Observed Sharpe (momentum): −0.738
- Expected max Sharpe (N=60): 3.048
- Deflated Sharpe: negative (strategy underperforms after multiple-testing adjustment)

---

## 6. Security Scan

| Check | Status |
|-------|--------|
| `.env` in `.gitignore` | ✅ PASS |
| `.env` tracked by git | ✅ PASS (not tracked) |
| Secrets outside `.env` | ✅ PASS (only env var names, no values) |
| API key leakage in reports | ✅ PASS |

**Verdict:** PASS

---

## 7. Blockers & Limitations

1. **QFQ download incomplete:** Verified working with `ts.pro_bar(api=pro, adj='qfq')` but full 5,433-stock download requires ~3 hours at max_workers=1.
2. **0 elite factors:** LLM-generated formulas frequently referenced non-existent columns (vwap, turnover, circ_mv). The prompt needs to explicitly list available columns.
3. **Holdout audit empty:** No elite factors to evaluate on holdout data.
4. **volume_shock IC anomaly:** 0.22 IC is suspiciously high and stable across years. Requires investigation for look-ahead bias or data artifact.

---

## 8. File Paths

| Artifact | Path |
|----------|------|
| Panel (2020-2024) | `data_teajoin_tushare/processed/ashare_panel_teajoin_tushare_2020_2024.parquet` |
| Baseline results | `results/baselines/baseline_teajoin_2020_2024_results.csv` |
| Robustness results | `results/robustness/robustness_teajoin_2020_2024_results.csv` |
| Annual results | `results/robustness/annual_teajoin_2020_2024_results.csv` |
| Multiple testing | `results/multiple_testing/multiple_testing_teajoin_2020_2024_results.csv` |
| Evolution factors | `runs/teajoin_full_2020_2024_20260621_1142/factors/generated_factors.jsonl` |
| Evolution evaluations | `runs/teajoin_full_2020_2024_20260621_1142/evaluations/` |
| Elite library | `runs/teajoin_full_2020_2024_20260621_1142/factors/elite_factor_library.json` |
| Holdout results | `runs/teajoin_full_2020_2024_20260621_1142/holdout/holdout_results.csv` |
| Run state | `runs/teajoin_full_2020_2024_20260621_1142/run_state.json` |
| Security report | `reports/security/security_scan_final_teajoin_2020_2024.md` |

---

## 9. Conclusion

**Top-Journal Empirical Readiness: NOT READY**

The 2020–2024 data layer is complete and passes all quality gates. However, the evolution pipeline produced 0 elite factors, preventing the holdout audit and the demonstration of a stable, out-of-sample predictive signal. The following must be addressed before declaring readiness:

1. Fix the LLM prompt to explicitly list available columns and forbid non-existent ones.
2. Investigate and resolve the volume_shock IC anomaly.
3. Complete QFQ download or clearly document the blocker.
4. Re-run evolution with improved prompts to generate at least a few factors with composite_score > 0.15.
5. Re-run holdout audit with non-empty elite library.

---

*Report generated: 2026-06-21*  
*Data source: tushare_compatible_proxy (Teajoin)*  
*No API keys are present in this report.*
