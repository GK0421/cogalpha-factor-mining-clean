# CogAlpha Paper Project — 2020-2024 FULL-MARKET EXTENSION UPDATE

> **Auditable LLM-Based Factor Discovery: Train-Only Evolution, No-Feedback Holdout Validation, and Evidence from China's A-Share Market**

---

## Current Status: 2020-2024 EXTENSION IN PROGRESS — NOT TOP-JOURNAL READY

This paper project has completed:
- Real A-share data (3-symbol pilot from AKShare)
- Real DeepSeek API calls
- Real Teajoin Tushare-compatible 2024 full-market data (5,433 symbols, 1.27M firm-days)
- Real baseline, robustness, and multiple-testing suite on full-market cross-section

**The 2020-2024 extension is currently in progress.** The run directory has been initialized and data download is underway. All pipeline stages will be re-executed on the multi-year panel once data coverage is complete.

| Item | Status |
|------|--------|
| AKShare full-market execution | [FAIL] BLOCKED |
| Teajoin Tushare 2024 execution | [OK] SUCCESS |
| 2020-2024 extension | [PENDING] IN_PROGRESS |
| Evolution | Pending |
| Holdout audit | Pending |
| Security scan | See reports |

---

## Evidence Level Tags

All files in this project use the following tags:

| Tag | Meaning |
|-----|---------|
| `SYNTHETIC_DATA` | Results from synthetic dataset |
| `MOCK_EVOLUTION` | Dry-run / mock LLM provider |
| `PLACEHOLDER_RESULT` | Template values |
| `REAL_A_SHARE_DATA` | Real A-share data (AKShare 3-symbol pilot) |
| `REAL_DEEPSEEK_COMPLETED` | Real DeepSeek API calls completed |
| `REAL_TEAJOIN_2024` | Real Teajoin 2024 full-market data |
| `REAL_TRAIN_EVAL_COMPLETED` | Train evaluation completed |
| `REAL_HOLDOUT_AUDIT_COMPLETED` | Holdout audit completed |
| `PROTOCOL_TEMPLATE` | Design-only |
| `PENDING` | Requires future implementation |

---

## Directory Structure

```
paper_project/
├── README_PAPER_PROJECT.md                       (this file)
├── reports/
│   ├── TEAJOIN_2020_2024_FINAL_EXECUTION_REPORT.md    (NEW)
│   ├── TEAJOIN_2020_2024_DATA_QUALITY_REPORT.md       (NEW)
│   ├── TEAJOIN_2020_2024_HOLDOUT_AUDIT_REPORT.md      (NEW)
│   ├── TEAJOIN_2020_2024_TOP_JOURNAL_READINESS.md     (NEW)
│   ├── FINAL_ACCEPTANCE_REPORT.md                     (updated)
│   ├── real_execution_summary.md                      (updated)
│   └── ...
├── tables/
├── figures/
└── manuscript/
```

---

## Safety & Security Rules

1. **No real API keys** in any file in `paper_project/`.
2. **No real A-share raw data** in `paper_project/`.
3. **No `outputs/`, `results/`, `logs/`, `cache/`** submitted to Git.
4. **No holdout feedback** to evolution/ranking/elite/mutation/crossover.
5. **No investment advice** in any manuscript or report.
6. **No claims of stable alpha** or guaranteed outperformance.
7. **No causal claims** from engineering validation.

---

## Git Status

- `paper_project/` is **not tracked** by Git.
- `.gitignore` excludes: `data/*.parquet`, `.env`, `config.yaml`, `scripts_local/`, `outputs/`, `results/`, `logs/`, `cache/`.
- No real `sk-` API keys found in any tracked file.

---

## Disclaimer

> This project is for **research reproducibility and documentation only**. It is not investment advice. No buy or sell recommendations are made. Past performance does not guarantee future results. All empirical results are based on real market data but should be interpreted with appropriate statistical caution. Independent replication is required before any empirical conclusion can be drawn.

---

*Last updated: 2026-06-21T03:56:43Z*