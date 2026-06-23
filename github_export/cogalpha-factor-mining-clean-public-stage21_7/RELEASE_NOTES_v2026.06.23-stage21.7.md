# Stage21.7 Final Archive: Research Strong / Production Reject

**Release Date:** 2026-06-23
**Status:** Research Strong / Production Reject
**Tag:** `v2026.06.23-stage21.7`

---

## 1. Summary

This is the final archive release of the CogAlpha Factor Mining Research Pipeline. After exhaustive validation across 21 stages, the project concludes that while the research pipeline successfully identifies statistically significant alpha factors, the resulting signal does not survive institutional production constraints.

**This is NOT a production-ready trading strategy.**

---

## 2. Final Verdict

- **Research Status:** Strong alpha discovery (Sharpe 3.89 in research)
- **Production Status:** REJECT_PRODUCTION (Sharpe 0.66 at 30bps cost)
- **Stage22 Allowed:** NO
- **Go-Live Allowed:** NO

---

## 3. Key Results

| Stage | Metric | Value | Context |
|-------|--------|-------|---------|
| 19 | Research Sharpe | 3.89 | P10_CANONICAL, no cost, decile-based |
| 20 | Research Sharpe | 3.34 | Rolling optimization, 30bps research cost |
| 21.6 | Production Sharpe | 0.66 | Best production result, fixed-N=200, 30bps |
| 21.6 | Alpha Quality Score | 71.2/100 | Research Strong, below production threshold |

---

## 4. Deprecated Results

The following results are **deprecated** and must not be cited as production outcomes:

- **P10_Original:** Contains OOS leakage (forward-looking RankIC weights)
- **Stage21 old production:** Contains fixed-cost bug (30bps per rebalance regardless of turnover)
- **Stage19/20 research Sharpe:** Research-only, not tradable
- **Stage21.5 corrected:** Diagnostic bridge result, not final production

See `DEPRECATED_RESULTS_REGISTER.md` for full details.

---

## 5. Production Validation

Stage21.6 performed the definitive production validation:

- Rebuilt the Portfolio-of-Portfolios engine from scratch
- Fixed the Stage21 cost model bug (turnover-proportional cost)
- Tested 36 production scenarios (4 factor sets × 2 weights × 2 freqs × 2 costs)
- Best production Sharpe: **0.66** (combined baseline, weekly, 30bps)
- Portfolio-of-Portfolios Sharpe: **0.01–0.45** (underperforms combined baseline)

**Conclusion:** The research alpha does not survive production constraints.

---

## 6. Why Stage22 Was Not Allowed

Stage22 requires a production Sharpe > 1.5 at 30bps cost. The best achieved Sharpe is 0.66 — a gap of 0.84 that is not recoverable with the current factor set and constraints. No further optimization, factor addition, or portfolio structure change was authorized.

---

## 7. Included Artifacts

- Final project verdict (`FINAL_PROJECT_VERDICT.md`)
- Deprecated results register (`DEPRECATED_RESULTS_REGISTER.md`)
- Report chain (8 reports from Stage18–Stage21.6)
- Production data tables (5 CSVs)
- Public README
- Security scan report
- Cleanup execution log and rollback table
- Final file manifest
- Test suite (`test_stage21_7_public_archive.py`)

---

## 8. Excluded Artifacts

- Raw market data (parquet, CSV, feather)
- API keys and credentials
- `.env` files
- Local absolute paths
- Intermediate cache files
- Scripts containing local paths or secrets
- Non-final archive run directories

---

## 9. Reproducibility Notes

The Python scripts for the research pipeline are retained. However:
- Original market data is **not** included
- Users must provide their own licensed market data
- `scripts_local/` scripts may contain local paths that need manual adjustment
- The `src/cogalpha/` module is preserved and can be reused with compatible data

---

## 10. Security Notes

A full security scan was performed on the public export. All blockers were resolved:
- No API keys or tokens found
- No `.env` files found
- No raw parquet data found
- No local absolute paths in public-facing documents
- All credentials and secrets removed or sanitized

---

## 11. Disclaimer

**This is a research artifact, not financial advice or a trading recommendation.**

The CogAlpha Factor Mining Pipeline demonstrates a validated research methodology for alpha discovery. The final verdict is **production rejection**. No live trading, production deployment, or investment action should be taken based on these results.

---

*This archive is final. No further stages are authorized.*
