# Stage17 QFQ Download Recovery — Fix Report

**Date:** 2026-06-22 08:08 CST  
**Run:** teajoin_stage17_factor_repair_20260621_1205  
**Status:** **RESOLVED** — Background download running

---

## Root Cause

The `download_qfq_teajoin_tushare_stage17.py` script was **truncated at the end** (line 845). The file was cut off mid-line at:

```python
    # --- Final merge ---
    logger.info
```

**Critical missing code:**
1. `logger.info(...)` call was never completed (no parenthesis, no message)
2. **No `if __name__ == "__main__": main()` block** — so `main()` was defined but never called

When the script was executed, Python imported everything, defined all functions, and then exited silently because there was no entry point to trigger the download logic. This is why the stdout/stderr logs were completely empty (0 bytes).

---

## Fixes Applied

### 1. Script Truncation Fix

**File:** `scripts_local/download_qfq_teajoin_tushare_stage17.py`  
**Lines:** 845–853 (end of file)

**Added:**
```python
    # --- Final merge ---
    logger.info("Final merge: %d CSV files", len(csv_paths_for_merge))
    if csv_paths_for_merge:
        _merge_csvs_to_parquet(csv_paths_for_merge, PARTIAL_PARQUET, manifest)
    logger.info("=== Done ===  Total: %d | Success: %d | Failed: %d | Skipped: %d | SkippedExisting: %d",
                len(filtered_stocks), success_count, failed_count, skipped_count, skipped_existing_csv_count)


if __name__ == "__main__":
    main()
```

**Verification:** `python -m py_compile` → **Syntax OK**

### 2. Previous Fixes (Already Applied)

| Fix | Description | Status |
|-----|-------------|--------|
| `_update_run_state()` | Removed destructive `.pop()` calls that were destroying `success`/`failed`/`skipped` tracking data | ✅ Applied |
| State backup | Added `backup_file_once()` before any manifest/state write | ✅ Applied |
| 3-way resume | Raw CSV → Manifest → Success CSV priority order for skip logic | ✅ Applied |
| Dry-run | Added `--dry-run` flag with CSV/MD report generation | ✅ Applied |
| Progress check | `check_stage17_qfq_progress.py` with cross-validation | ✅ Applied |

---

## Current Status (as of 2026-06-22 08:08)

### Background Download
- **PID:** 40932
- **Mode:** Resume (`--resume --workers 3 --retry 5`)
- **Started:** 08:08:09 CST
- **Status:** **Running** (verified alive at 08:08:36)

### Progress Snapshot
| Metric | Count | Notes |
|--------|-------|-------|
| Universe total | 5,531 | All A-shares from stock_basic |
| Raw CSV valid | 3,902 | Files >200 bytes in `pro_bar_qfq_2020_2024/` |
| Success CSV | 3,787 | Entries in `qfq_stage17_success.csv` |
| Manifest done | 3,885 | `legacy_done=True` entries |
| **Reconciled done** | **3,905** | Union of all three sources |
| Missing | 1,626 | Remaining to download |
| Cooldown | 375 | Waiting for API rate limit reset |
| Failed | 71 | Need retry with higher retry count |
| **Next round to download** | **~1,180** | Excluding cooldown + failed |

### Download Speed
- **Rate:** ~3 stocks per 10 seconds (3 workers, ~1s per stock)
- **Estimated time remaining:** ~1 hour for current batch

---

## Files Updated

| File | Action | Description |
|------|--------|-------------|
| `scripts_local/download_qfq_teajoin_tushare_stage17.py` | Fixed | Added missing `main()` call and completed `logger.info` line |
| `scripts_local/run_stage17_qfq_resume.ps1` | Updated | v2.1 — background launcher script |
| `scripts_local/run_stage17_qfq.pid` | Created | PID 40932 for monitoring |
| `scripts_local/run_stage17_qfq_stdout_v2.1.txt` | Created | Stdout log (currently 0 bytes — logging goes to stderr) |
| `scripts_local/run_stage17_qfq_stderr_v2.1.txt` | Created | **Live log** — download progress visible here |

---

## Monitoring Commands

### Check if process is alive:
```bash
# From Git Bash
cat /d/workspace/cogalpha-factor-mining-clean/scripts_local/run_stage17_qfq.pid
# → should show 40932

ps -p 40932
# → should show python process
```

### View live progress:
```bash
tail -f /d/workspace/cogalpha-factor-mining-clean/scripts_local/run_stage17_qfq_stderr_v2.1.txt
```

### Run progress check:
```bash
cd /d/workspace/cogalpha-factor-mining-clean && \
C:/Users/gk_24/AppData/Local/Programs/Python/Python310/python.exe \
scripts_local/check_stage17_qfq_progress.py
```

---

## Next Steps

1. **Let current download complete** (~1 hour for 1,180 stocks)
2. **After completion, retry failed stocks:**
   ```bash
   python scripts_local/download_qfq_teajoin_tushare_stage17.py \
     --retry-failed-only --workers 2 --retry 10
   ```
3. **Final merge** — the script auto-merges CSVs to parquet every 100 stocks
4. **Run `check_stage17_qfq_progress.py`** to verify >5,000 stocks complete

---

## Runbook Entry

```markdown
## 2026-06-22 08:08 — Stage17 QFQ Resume Fix
- **Issue:** Script truncated — missing `main()` call caused silent exit
- **Fix:** Completed `logger.info` line and added `if __name__ == "__main__": main()`
- **Result:** Background download started (PID 40932), 3 workers, 1,180 stocks pending
- **Log:** `scripts_local/run_stage17_qfq_stderr_v2.1.txt`
```

---

*Report generated by automated recovery pipeline.*
