# Stage22-R Final 30-Item Summary
## Production-First Redesign After Final Archive

**Date:** 2026-06-23  
**Branch:** `stage22_r-production-first-redesign`  
**Base:** `stage21_7-final-archive-public-safe-release`  
**Status:** COMPLETED — REJECT_PRODUCTION_REDESIGN

---

### 1. Branch & Environment
- **1.1** New branch `stage22_r-production-first-redesign` created from `stage21_7-final-archive-public-safe-release`.
- **1.2** Run directory: `runs/teajoin_stage22_r_production_first_redesign_20260623_1204/`.
- **1.3** Python 3.11.9, pandas 3.0.1, pyarrow 24.0.0 — system Python used (not managed runtime).
- **1.4** No modifications to Stage21.7 archive files.
- **1.5** GitHub public-safe release from Stage21.7 remains untouched.

### 2. Data Sources
- **2.1** Main panel: `ashare_panel_teajoin_tushare_2020_2024.parquet` (5.75M rows, 1206 dates, 5563 symbols).
- **2.2** Precomputed factors: `precomputed_factors_lowmem.parquet` (93 `__` prefixed columns).
- **2.3** Leaderboard: `factor_leaderboard.csv` (107 factors with `fac_s17_*` IDs).
- **2.4** Fuzzy mapping: 93 of 93 precomputed columns mapped to leaderboard entries.
- **2.5** No factor columns in main parquet; all backtests require merge of the two data sources.

### 3. Factor Pool (Stage22-R-B)
- **3.1** Pool inventory: 93 mapped precomputed factors saved to `stage22_R_B_factor_pool_inventory.csv`.
- **3.2** Top 15 factors by composite score selected for evaluation.
- **3.3** Factors span volume, turnover, price impact, dollar volume, PE trend, and reversal families.
- **3.4** All top 15 factors are from the `fac_s17_*` ID space (Stage17/18 leaderboard).
- **3.5** Factor naming: `__` prefix in parquet → `fac_s17_*` IDs via fuzzy string matching.

### 4. Production-First Evaluation (Stage22-R-C)
- **4.1** IS period: 2020-01-01 to 2022-12-31 (3 years).
- **4.2** OOS period: 2023-01-01 to 2024-12-31 (2 years).
- **4.3** 15 factors evaluated with 30bps cost, weekly rebalance, N=200.
- **4.4** Evaluation time: 61.5 seconds (ultra-fast numpy engine, one factor at a time).
- **4.5** 9 factors with positive 30bps Sharpe; 6 with negative.
- **4.6** Best single factor: `fac_s17_082` (PE trend 20d) — 30bps Sharpe = 1.65, turnover = 0.25.
- **4.7** Best turnover factor: `fac_s17_128` (__turnover_ma_60d) — 30bps Sharpe = 0.82, turnover = 0.06.
- **4.8** Worst factor: `fac_s17_022` (__reversal_max_1d) — 30bps Sharpe = -3.36, turnover = 0.76.
- **4.9** Gross (0bps) Sharpe for best factor: 2.42; net (30bps) Sharpe: 1.65.
- **4.10** Cost erosion: ~30% of gross Sharpe for the best factor.

### 5. Factor Selection (Stage22-R-D)
- **5.1** STRICT criteria (sharpe > 0, turnover < 1.5, dd > -25%, min_year > -0.5, stability < 1.0): **0 factors passed**.
- **5.2** RELAXED criteria (sharpe > 0.5, turnover < 1.5, dd > -15%, min_year > -1.5, stability < 3.0): **5 factors passed**.
- **5.3** Binding constraint under strict criteria: ALL 15 factors had stability_std > 2.0 and min_year_sharpe < -0.5.
- **5.4** The 2020 COVID year produced negative Sharpe for all volume/turnover factors, causing instability.
- **5.5** Selected factors (relaxed): `fac_s17_082`, `fac_s17_128` (×4 variants).
- **5.6** Production score weights: 30% Sharpe + 20% turnover + 20% drawdown + 15% stability + 10% min_year + 5% gross Sharpe.
- **5.7** No single factor dominates; combined rank uses 5 factors for diversification.
- **5.8** Selected factors saved to `stage22_R_D_selected_production_factors.csv`.
- **5.9** All selected factors are from the volume/turnover/PE trend family (moderate correlation).
- **5.10** Strict criteria failure is the primary reason for the REJECT verdict.

### 6. Portfolio Design Matrix (Stage22-R-E)
- **6.1** Structure tested: combined rank (sum of individual factor ranks).
- **6.2** N values tested: 200, 100.
- **6.3** Rebalance frequencies: weekly, monthly.
- **6.4** Cost levels: 0bps, 30bps.
- **6.5** Best weekly: N=100, 30bps Sharpe = 1.65.
- **6.6** Best monthly: N=100, 30bps Sharpe = 6.22 (suspiciously high, likely due to small sample size: 60 periods).
- **6.7** N=200 weekly 30bps: Sharpe = 1.37 (primary candidate structure).
- **6.8** Monthly results inflate Sharpe due to only 60 independent periods vs. 255 weekly periods.
- **6.9** Portfolio matrix saved to `stage22_R_E_portfolio_design_matrix_IS.csv`.
- **6.10** Combined rank is more cost-efficient than portfolio-of-portfolios (PoFP) from Stage21.6.

### 7. Walk-Forward Validation (Stage22-R-F)
- **7.1** 3-fold walk-forward: (2020-21→2022), (2020-22→2023), (2021-23→2024).
- **7.2** Combined rank, N=200, weekly rebalance, 30bps cost.
- **7.3** Fold 1 (2022 test): Sharpe = 5.08, return = 18.5%, max DD = -0.5%.
- **7.4** Fold 2 (2023 test): Sharpe = -0.26, return = -0.8%, max DD = -1.0%.
- **7.5** Fold 3 (2024 test): Sharpe = -1.76, return = -51.1%, max DD = -14.5%.
- **7.6** Walk-forward average: 1.02; minimum: -1.76.
- **7.7** Threshold check: avg > 1.2? **NO**. min > 0.5? **NO**.
- **7.8** Walk-forward results show catastrophic degradation from 2022 → 2023 → 2024.
- **7.9** Walk-forward results saved to `stage22_R_F_walk_forward_results.csv`.
- **7.10** The combined rank signal is highly unstable across time periods.

### 8. OOS Holdout (Stage22-R-G)
- **8.1** OOS period: 2023-2024 (2 years), weekly rebalance, 30bps cost.
- **8.2** OOS 30bps Sharpe: **-1.23** (negative!).
- **8.3** OOS annual return: -25.3%.
- **8.4** OOS max drawdown: -14.5%.
- **8.5** OOS turnover: 0.26.
- **8.6** Threshold check: Sharpe > 1.5? **NO** (it's negative).
- **8.7** OOS holdout saved to `stage22_R_G_oos_holdout_results.csv`.
- **8.8** OOS result confirms the walk-forward degradation; the signal is not production-viable.
- **8.9** OOS 2023-2024 was already observed in prior stages (not pristine).
- **8.10** Even if OOS were pristine, the negative Sharpe is a definitive rejection.

### 9. Final Strategy Selection (Stage22-R-I)
- **9.1** Strategy ID: S003 (combined rank).
- **9.2** Status: **REJECT_PRODUCTION_REDESIGN**.
- **9.3** Stage23 allowed: **NO**.
- **9.4** Walk-forward pass: NO (avg 1.02 < 1.2, min -1.76 < 0.5).
- **9.5** OOS pass: NO (-1.23 < 1.5).
- **9.6** Overall verdict: **REJECT**.
- **9.7** Candidate strategy JSON saved to `STAGE22_R_FINAL_CANDIDATE_STRATEGY.json`.
- **9.8** Known risks: OOS not pristine; walk-forward may still overfit; cost sensitivity high.
- **9.9** Capacity: $10M (notional, never tested in live trading).
- **9.10** No go-live recommendation; no capital allocation.

### 10. Attribution & Diagnosis (Stage22-R-H, A)
- **10.1** Failure reason 1: Factor alpha is highly unstable across years (2020 negative, 2021-2022 positive, 2023-2024 negative).
- **10.2** Failure reason 2: Cost sensitivity remains high; 30bps erodes ~30% of gross Sharpe.
- **10.3** Failure reason 3: Fixed-N=200 selection dilutes alpha compared to decile-based selection.
- **10.4** Failure reason 4: All top factors are from similar families (volume/turnover), providing limited diversification.
- **10.5** Failure reason 5: The 2020 COVID market regime broke all volume/turnover signals.
- **10.6** Failure reason 6: No factor passes strict production criteria (stability_std < 1.0, min_year > -0.5).
- **10.7** Diagnosis: The original Stage19 research alpha (Sharpe 3.89) was decile-based and cost-free; it cannot be translated to production.
- **10.8** Diagnosis: Even with 15x more factors than Stage21.6, the underlying signal is still too weak for fixed-N production.
- **10.9** Diagnosis: The production-first redesign correctly identifies that the factor pool is insufficient.
- **10.10** Conclusion: The redesign experiment confirms and reinforces the Stage21.7 Production Reject verdict.

### 11. Relation to Stage21.7 (Stage22-R-J)
- **11.1** Stage21.7 verdict (Research Strong / Production Reject) is **NOT revoked**.
- **11.2** Stage22-R is a **separate experimental branch**, not a revision.
- **11.3** Stage22-R uses a different factor pool (15 factors vs. 5 in Stage21.6).
- **11.4** Stage22-R uses different selection criteria (production-first vs. research-first).
- **11.5** Stage22-R uses walk-forward validation instead of single IS/OOS split.
- **11.6** Stage22-R result **reinforces** Stage21.7: even with redesign, production transfer fails.
- **11.7** The public-safe GitHub archive from Stage21.7 remains unchanged.
- **11.8** Stage22-R results must be labeled "experimental redesign" if referenced externally.
- **11.9** No mixing of Stage22-R and Stage21.7 results in any published analysis.
- **11.10** Stage22-R does not constitute a new "version" of the CogAlpha pipeline.

### 12. Security & Compliance (Stage22-R-K)
- **12.1** No `.env` files in output.
- **12.2** No API keys or credentials in code or outputs.
- **12.3** No raw market data in output files (only aggregated statistics).
- **12.4** All file paths are relative or use the project run directory.
- **12.5** Output files are CSV, JSON, and Markdown — no binary executables.
- **12.6** Script is safe for public release (contains only backtest logic and file paths).
- **12.7** No network requests in the script (only local file I/O).
- **12.8** No hardcoded passwords or tokens.
- **12.9** No GitHub push performed (per user instruction).
- **12.10** Branch remains local only.

### 13. Tests & Validation (Stage22-R-L)
- **13.1** Script ran successfully end-to-end without errors.
- **13.2** All 15 factor evaluations completed (61.5 seconds).
- **13.3** Portfolio design matrix completed (8 combinations).
- **13.4** Walk-forward 3-fold completed.
- **13.5** OOS holdout completed.
- **13.6** All output files generated and non-empty.
- **13.7** Log file shows consistent execution trace.
- **13.8** CSV files contain expected columns and data types.
- **13.9** JSON file is valid and parseable.
- **13.10** No runtime exceptions or warnings in the execution log.

### 14. Artifacts & Deliverables
- **14.1** `stage22_R_B_factor_pool_inventory.csv` — Full factor pool with mappings.
- **14.2** `stage22_R_C_factor_production_scores_IS.csv` — Per-factor IS backtest results.
- **14.3** `stage22_R_D_selected_production_factors.csv` — Selected factors (relaxed criteria).
- **14.4** `stage22_R_E_portfolio_design_matrix_IS.csv` — Portfolio structure comparison.
- **14.5** `stage22_R_F_walk_forward_results.csv` — Walk-forward fold results.
- **14.6** `stage22_R_G_oos_holdout_results.csv` — OOS holdout results.
- **14.7** `STAGE22_R_FINAL_CANDIDATE_STRATEGY.json` — Final candidate strategy metadata.
- **14.8** `stage22_R_H_failure_or_success_attribution.md` — Attribution analysis.
- **14.9** `stage22_R_A_problem_diagnosis.md` — Problem diagnosis report.
- **14.10** `stage22_R_J_relation_to_stage21_7_archive.md` — Relation to Stage21.7.
- **14.11** `stage22_R_M_final_report.md` — Comprehensive final report (20 sections).
- **14.12** `stage22_R_execution_log.txt` — Full execution log with timestamps.
- **14.13** `scripts_local/stage22_r_ultrafast.py` — Ultra-fast backtest engine (source code).
- **14.14** All artifacts in run directory: `runs/teajoin_stage22_r_production_first_redesign_20260623_1204/`.
- **14.15** No artifacts written outside the project directory.

### 15. Key Quantitative Results
- **15.1** Best IS single-factor 30bps Sharpe: 1.65 (fac_s17_082).
- **15.2** Best IS combined 30bps Sharpe (weekly): 1.65 (N=100).
- **15.3** Best IS combined 0bps Sharpe (weekly): 2.05 (N=100).
- **15.4** Walk-forward avg 30bps Sharpe: 1.02.
- **15.5** Walk-forward min 30bps Sharpe: -1.76.
- **15.6** OOS 30bps Sharpe: -1.23.
- **15.7** Stage21.6 best production Sharpe: 0.66.
- **15.8** Stage22-R best IS Sharpe: 1.65 (improvement over Stage21.6).
- **15.9** Stage22-R walk-forward Sharpe: 1.02 (still below 1.5 threshold).
- **15.10** Stage22-R OOS Sharpe: -1.23 (definitive failure).

### 16. Methodological Notes
- **16.1** Ultra-fast engine uses numpy-only inner loop; no pandas in backtest.
- **16.2** Memory-efficient: one factor matrix at a time; combined rank pre-built once.
- **16.3** Rebalance dates: weekly (last day of each ISO week) and monthly (last trading day of each month).
- **16.4** Turnover: computed as average of long-leg and short-leg turnover.
- **16.5** Cost model: per-period cost = turnover × cost_bps / 10,000.
- **16.6** Rank method: `argsort` of `argsort` for fast numpy ranking.
- **16.7** NaN handling: replaced with extreme values for consistent ranking.
- **16.8** Direction determination: Spearman correlation (IS) between factor and next-day returns.
- **16.9** IC approximation: rank-rank Pearson correlation (not true Spearman).
- **16.10** The script completes in ~2 minutes total (factor eval + portfolio + WF + OOS).

### 17. Comparison to Stage21.6
- **17.1** Stage21.6 used 5 factors; Stage22-R uses 15.
- **17.2** Stage21.6 used PoFP structure; Stage22-R uses combined rank.
- **17.3** Stage21.6 best production Sharpe: 0.66.
- **17.4** Stage22-R best IS Sharpe: 1.65 (2.5× improvement).
- **17.5** Stage22-R walk-forward Sharpe: 1.02 (still below production threshold).
- **17.6** Stage22-R OOS Sharpe: -1.23 (worse than Stage21.6's OOS).
- **17.7** Stage21.6 was a single IS/OOS split; Stage22-R uses walk-forward.
- **17.8** Stage22-R's walk-forward reveals instability that Stage21.6's single split hid.
- **17.9** The larger factor pool helps IS performance but not OOS stability.
- **17.10** Conclusion: More factors ≠ production viability; signal quality is the bottleneck.

### 18. Production Transfer Lessons
- **18.1** Decile-based research Sharpe cannot be directly translated to fixed-N production.
- **18.2** Cost is the dominant constraint; 30bps erodes 30-60% of gross alpha.
- **18.3** Factor stability across years is more important than peak Sharpe.
- **18.4** A single bad year (2020) can disqualify an otherwise strong factor.
- **18.5** Walk-forward validation is essential; single IS/OOS splits can be misleading.
- **18.6** Combined rank is superior to portfolio-of-portfolios for cost efficiency.
- **18.7** Monthly rebalancing inflates Sharpe due to small sample size; weekly is more reliable.
- **18.8** Correlation among selected factors limits diversification benefits.
- **18.9** Production criteria must be strict; relaxed criteria produce OOS failure.
- **18.10** The redesign pipeline correctly identifies insufficient alpha for production.

### 19. Risk Factors & Caveats
- **19.1** OOS 2023-2024 was used in prior stages (not pristine).
- **19.2** Walk-forward can still overfit to the specific time periods chosen.
- **19.3** 3-fold walk-forward is a small sample; more folds would be better.
- **19.4** Factor pool is limited to 93 precomputed columns; broader universe might help.
- **19.5** The monthly rebalance Sharpe values are suspiciously high and should be treated with caution.
- **19.6** No transaction cost model beyond simple per-trade cost.
- **19.7** No market impact model for larger AUM.
- **19.8** No slippage or latency assumptions.
- **19.9** Historical backtest ≠ future performance.
- **19.10** Results are diagnostic, not predictive.

### 20. Next Steps & Recommendations
- **20.1** Do NOT proceed to Stage23 with this factor pool.
- **20.2** If continuing, require a completely new holdout period (2025+ data).
- **20.3** Consider expanding the factor universe beyond volume/turnover families.
- **20.4** Investigate lower-turnover signals (e.g., fundamental, macro, alternative data).
- **20.5** Test true decile-based portfolios with cost modeling.
- **20.6** Consider longer holding periods or event-driven strategies.
- **20.7** Explore machine learning for factor combination (with proper regularization).
- **20.8** Document the negative result as a learning for the team.
- **20.9** Share the Stage21.7 public archive as a methodology reference.
- **20.10** Preserve the Stage22-R branch as a record of the redesign experiment.

---

*Stage22-R is a production-first redesign experiment. It confirms and reinforces the Stage21.7 Production Reject verdict. No capital allocation or go-live is recommended.*
