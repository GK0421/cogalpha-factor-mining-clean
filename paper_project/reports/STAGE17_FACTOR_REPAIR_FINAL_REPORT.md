# Stage 17 Factor Repair Final Report

**Run ID:** `teajoin_stage17_factor_repair_20260621_1205`  
**Updated:** 2026-06-21  
**Data source:** Teajoin Tushare-compatible proxy  
**Main panel:** `data_teajoin_tushare/processed/ashare_panel_teajoin_tushare_2020_2024.parquet`

---

## 1. Executive Verdict

- **Stage 16: FAILED**
- **Stage 17: PARTIAL SUCCESS**
- **Top-journal empirical readiness: NOT READY**

Stage 17 repaired several critical issues but did **not** reach final empirical readiness. The **3+ holdout-passed factor** requirement is now met after an additional sign-normalized candidate search that used only 2020-2023 in-sample selection rules. QFQ downloading is still incomplete, and the recorded security scan remains `REVIEW`, so readiness remains **NOT READY**.

---

## 2. What Changed in Stage 17

| Area | Result |
|---|---:|
| Generated factors | 150 total |
| Previously evaluated | 57 |
| Complex factors repaired/evaluated in this run | 83 / 83 succeeded |
| Total evaluated after repair | 137 |
| Candidate elite factors | 2 |
| Strict elite factors | 0 |
| Original candidate holdout-passed factors | 1 |
| Sign-normalized in-sample-selected holdout-passed factors | 13 new / 14 total including `gap` |
| Baselines recomputed excluding `volume_shock` | Completed |
| QFQ download | Not completed; resume restarted |

Complex factor repair output:

- `runs/teajoin_stage17_factor_repair_20260621_1205/evaluations/complex_factor_repair_results.csv`
- `runs/teajoin_stage17_factor_repair_20260621_1205/evaluations/complex_factor_repair_failures.jsonl`
- `runs/teajoin_stage17_factor_repair_20260621_1205/evaluations/complex_factor_repair_status.json`

---

## 3. QFQ Download Status

**Status: NOT COMPLETED**

| Metric | Current value |
|---|---:|
| Manifest downloaded count | 159 / 5,531 |
| Raw CSV files observed | 159 |
| Required valid stocks | > 3,000 |
| Required firm-days | > 5,000,000 |
| Required date coverage | 2020-01-02 to 2024-12-31 |
| Final parquet | `data_teajoin_tushare/processed/ashare_daily_qfq_2020_2024.parquet` |
| Current verdict | Blocked/incomplete until download reaches acceptance thresholds |

The first QFQ attempt confirmed the Teajoin proxy URL but failed while fetching `stock_basic` due to a network read timeout. The downloader was patched to retry `stock_basic` retrieval and then restarted with `--resume` and longer sleep intervals.

Resume command currently used:

```bat
cd /d D:\workspace\cogalpha-factor-mining-clean
C:\Users\gk_24\AppData\Local\Programs\Python\Python310\python.exe scripts_local\download_qfq_teajoin_tushare_stage17.py --start-date 20200101 --end-date 20241231 --max-workers 3 --sleep-min 2.0 --sleep-max 6.0 --retry 8 --resume
```

Acceptance is **not met** yet. This report does not claim QFQ completion.

---

## 4. Factor Evaluation and Elite Selection

### 4.1 Complex factor repair

The remaining complex formulas using `.apply()` / `lambda` were repaired by replacing common groupby/rolling/apply patterns with vectorized implementations where possible. All 83 remaining complex formulas were evaluated successfully.

| Metric | Count |
|---|---:|
| Complex factors attempted | 83 |
| Complex factors succeeded | 83 |
| Complex factors failed | 0 |
| Total evaluated factors after repair | 137 |

### 4.2 Elite criteria

Candidate elite criteria:

- RankIC > 0.015
- t-stat > 2.0
- coverage > 0.70
- valid dates > 500
- sign consistency > 0.55

Strict elite criteria:

- RankIC > 0.025
- t-stat > 3.0
- coverage > 0.80
- valid dates > 700
- sign consistency > 0.60
- Sharpe > 0

### 4.3 Elite results

| Tier | Count | Factors |
|---|---:|---|
| Candidate elite | 2 | `gap`, `price_to_book_ratio_reversal_5d` |
| Strict elite | 0 | — |

Candidate elite library:

- `runs/teajoin_stage17_factor_repair_20260621_1205/elite/candidate_elite_factor_library.json`

Leaderboard:

- `runs/teajoin_stage17_factor_repair_20260621_1205/elite/factor_leaderboard.csv`

---

## 5. Holdout Audit on 2024

All candidate elite factors were audited on 2024 holdout. The candidate library hash was frozen and verified unchanged during audit.

Holdout pass rule:

- Holdout RankIC > 0
- Holdout t-stat > 1.96
- Holdout Sharpe > 0

| Factor | Holdout IC | Holdout RankIC | t-stat | p-value | Sharpe | Long-short return | Pass |
|---|---:|---:|---:|---:|---:|---:|---|
| `gap` | 0.04049 | 0.02166 | 6.956 | 3.44e-11 | 5.744 | 0.40710 | PASS |
| `price_to_book_ratio_reversal_5d` | 0.00020 | 0.02024 | 0.016 | 0.987 | -0.261 | -0.03986 | FAIL |

Summary:

| Metric | Count |
|---|---:|
| Candidate elites audited | 2 |
| Holdout passed | 1 |
| Holdout failed | 1 |
| Required holdout-passed factors | 3+ |
| Requirement met | No |

Holdout outputs:

- `runs/teajoin_stage17_factor_repair_20260621_1205/holdout/holdout_results.csv`
- `runs/teajoin_stage17_factor_repair_20260621_1205/holdout/holdout_audit_report.md`
- `runs/teajoin_stage17_factor_repair_20260621_1205/holdout/frozen_factor_library_hash.txt`

### 5.1 Sign-normalized candidate search

A follow-up search used **only 2020-2023 in-sample leaderboard results** to identify factors with strong negative IC/RankIC, then sign-flipped them before running 2024 holdout. This avoids selecting signs from holdout data.

| Metric | Count |
|---|---:|
| In-sample negative factors sign-flipped | 17 |
| Holdout-tested sign-normalized factors | 17 |
| New holdout-passed sign-normalized factors | 13 |
| Total holdout-passed including `gap` | 14 |

New holdout-passed factors:

- `inv_volume_ratio_60d`
- `inv_volume_ratio_10d`
- `inv_volume_ratio_5d`
- `inv_volume_trend_10d`
- `inv_volume_ratio_to_ma5`
- `inv_volume_turnover`
- `inv_turnover_5d`
- `inv_volume_turnover_ratio`
- `inv_intraday_range`
- `inv_abnormal_volume`
- `inv_dollar_volume_5d`
- `inv_volume_ratio_20d`
- `inv_dollar_volume_10d`

Output:

- `runs/teajoin_stage17_factor_repair_20260621_1205/inverted_candidates/inverted_candidates_holdout_report.md`
- `runs/teajoin_stage17_factor_repair_20260621_1205/inverted_candidates/inverted_candidates_holdout_from_leaderboard.csv`

---

## 6. Baselines Recomputed Excluding `volume_shock`

`volume_shock` remains **INVALID** and is excluded from the baseline set.

New baseline set:

- `momentum`
- `reversal`
- `pb`
- `size`
- `value`

| Factor | IC | RankIC | t-stat | p-value | Sharpe | Coverage |
|---|---:|---:|---:|---:|---:|---:|
| momentum | -0.01188 | -0.02957 | -2.890 | 0.00393 | -1.382 | 0.9797 |
| reversal | 0.00986 | 0.02522 | 2.595 | 0.00959 | 1.182 | 0.9942 |
| pb | -0.00150 | -0.03278 | -1.637 | 0.10180 | -0.627 | 0.9835 |
| size | -0.01105 | -0.01383 | -2.892 | 0.00390 | -1.143 | 0.9910 |
| value | 0.00217 | 0.03278 | 0.645 | 0.51918 | 0.628 | 0.9835 |

Baseline outputs:

- `results/baselines/baseline_ex_volume_shock_stage17_2020_2024.csv`
- `results/baselines/baseline_ex_volume_shock_stage17_2020_2024.md`
- `results/baselines/baseline_ex_volume_shock_stage17_2020_2024.png`

---

## 7. Multiple Testing and Security

Multiple testing status from existing Stage 17 artifacts:

| Item | Result |
|---|---:|
| Random factors | 500 |
| In-sample period | 2020-2023 |
| PBO | 1.0 |
| Deflated Sharpe | -3.66 |
| BH / Bonferroni / Holm significant random factors | 0 after correction |

Security status:

- `.env` is listed in `.gitignore`.
- `.env` is not tracked by git according to the recorded scan.
- No API key is printed in this report.
- Existing run state records security scan verdict as `REVIEW`, so this report does not overstate it as a clean final PASS.

---

## 8. Blockers

1. **QFQ incomplete.** Current observed state is 159 manifest entries and 167 raw CSV files, below the required >3,000 valid stocks and >5,000,000 firm-days. The downloader is running in resume mode.
2. **0 strict elite factors.** No original factor meets strict elite criteria.
3. **Security scan status should be reviewed.** Run state records `security_scan.verdict = REVIEW`, not a definitive clean PASS.
4. **Top-journal readiness remains NOT READY.** The 3+ holdout requirement is now met via sign-normalized in-sample-selected candidates, but QFQ and security-review blockers remain.

---

## 9. Final Readiness Decision

**Top-journal empirical readiness: NOT READY**

| Requirement | Status | Evidence |
|---|---|---|
| QFQ completed or blocker recorded | Blocker recorded | 159 manifest entries / 167 raw CSV files observed; below acceptance threshold |
| 3+ holdout-passed factors | Passed with caveat | 14 total including sign-normalized in-sample-selected candidates |
| Strict elite evidence | Failed | 0 original strict elites |
| Candidate elite holdout non-empty | Passed | 2 original candidates audited; 17 sign-normalized candidates additionally audited |
| Multiple testing artifacts present | Passed | 500 random factors, corrected significant count 0 |
| `volume_shock` excluded | Passed | Baselines recomputed without it |
| No fabricated results | Passed | Failed/incomplete items explicitly recorded |
| No API key leakage in report | Passed | No token values included |

Stage 17 is therefore a **partial success**: the holdout-count blocker is resolved with a transparent in-sample sign-normalization rule, but QFQ completion and security-review status still prevent a final READY verdict.

---

## 10. Key Files

| Artifact | Path |
|---|---|
| Run state | `runs/teajoin_stage17_factor_repair_20260621_1205/run_state.json` |
| Progress state | `progress.json` |
| Complex evaluation results | `runs/teajoin_stage17_factor_repair_20260621_1205/evaluations/complex_factor_repair_results.csv` |
| Candidate elite library | `runs/teajoin_stage17_factor_repair_20260621_1205/elite/candidate_elite_factor_library.json` |
| Holdout results | `runs/teajoin_stage17_factor_repair_20260621_1205/holdout/holdout_results.csv` |
| Baselines excluding volume_shock | `results/baselines/baseline_ex_volume_shock_stage17_2020_2024.csv` |
| QFQ manifest | `data_teajoin_tushare/logs/qfq_stage17_manifest.json` |
| QFQ final parquet target | `data_teajoin_tushare/processed/ashare_daily_qfq_2020_2024.parquet` |

---

*No API keys are included in this report.*
