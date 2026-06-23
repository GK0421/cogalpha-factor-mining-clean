# Stage17 QFQ Resume Dry-run Report

**Time**: 2026-06-22T08:07:39.070928
**Project**: D:\workspace\cogalpha-factor-mining-clean

## Summary

| Metric | Value |
|--------|-------|
| Universe total | 5531 |
| Raw CSV (valid) | 3884 |
| Success CSV | 3778 |
| Manifest done | 3884 |
| 3-way reconciled | 3884 |
| Failed | 70 |
| Cooldown | 375 |
| Skipped this round | 3884 |
| Pending download | 1577 |
| Cooldown excluded | 5 |
| Failed excluded | 65 |

## Status

- **Resume mode**: True
- **Retry-failed-only**: False
- **Workers**: 3
- **Schema version**: 2

## Next Steps

- If pending > 0: run actual download with `--resume --workers 3`
- If failed > 0: run `--retry-failed-only --workers 2` after main download
- If cooldown > 0: they will auto-resume when cooldown expires
