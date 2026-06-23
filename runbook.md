# Stage17 QFQ Download Runbook

## 2026-06-22 08:08 — Stage17 QFQ Resume Fix

- **Issue:** Script truncated — missing `main()` call caused silent exit (empty stdout/stderr logs, 0 bytes)
- **Fix:** Completed `logger.info` line and added `if __name__ == "__main__": main()` block
- **Result:** Background download started (PID 40932), 3 workers, 1,180 stocks pending
- **Log:** `scripts_local/run_stage17_qfq_stderr_v2.1.txt`

## 2026-06-22 09:06 — Phase 1 Complete

- **Status:** 5,093 / 5,531 stocks (92.1%) complete
- **New downloads:** 1,191 stocks (3,902 → 5,093)
- **Missing:** 438 (375 cooldown + 88 failed)
- **Can merge:** YES (≥3,000)

---

## Quick Commands

### Check download progress (legacy log)
tail -f /d/workspace/cogalpha-factor-mining-clean/scripts_local/run_stage17_qfq_stderr_v2.1.txt

### Run full progress check
cd /d/workspace/cogalpha-factor-mining-clean && C:/Users/gk_24/AppData/Local/Programs/Python/Python310/python.exe scripts_local/check_stage17_qfq_progress.py

### Retry cooldown stocks (after API limit resets)
python scripts_local/download_qfq_teajoin_tushare_stage17.py --resume --workers 2 --retry 5 --sleep-min 2 --sleep-max 5

### Retry failed stocks (higher retry count)
python scripts_local/download_qfq_teajoin_tushare_stage17.py --retry-failed-only --workers 2 --retry 10

---

## Current Status (as of 09:06)
| Metric | Count |
|--------|-------|
| Universe | 5,531 |
| Raw CSV valid | **5,093** |
| Success CSV | 4,003 |
| Manifest done | 5,093 |
| **Missing** | **438** |
| Cooldown | 375 |
| Failed | 88 |

## Next Actions
1. ✅ Main download complete (1,191 new stocks)
2. ✅ Retry-failed-only attempted (88 stocks, no data in Tushare)
3. ⏳ **Optional:** Retry cooldown stocks after API limit reset (1–24 hours)
4. ⏳ **Optional:** Merge 5,093 CSVs to parquet for downstream analysis

---

## Key Files
- `reports_local/stage17_qfq_final_completion_report.md` — Full report
- `reports_local/stage17_qfq_recovery_fix_report.md` — Bug fix details
- `reports_local/progress/stage17_qfq_progress_check.md` — Latest progress
- `scripts_local/run_stage17_qfq_resume.ps1` — Resume launcher
- `scripts_local/run_stage17_qfq_retry_failed.ps1` — Retry-failed launcher
