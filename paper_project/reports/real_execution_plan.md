# Real Execution Plan

This document provides the exact commands and procedures required to execute the CogAlpha pipeline on real data and with the real DeepSeek API. **These commands are verified for correctness but have not been executed in the current environment.**

---

## Prerequisites

Before running any real execution command, verify the following:

1. **DEEPSEEK_API_KEY is set** as an environment variable or in a local `.env` file.
2. **AKShare is installed** for A-share data download.
3. **Python environment** is activated and `cogalpha` is installed (`pip install -e .`).
4. **Disk space** is sufficient for multi-year daily data on 5000+ stocks (~2–5 GB).

---

## Phase 1: Data Download

```bash
# Download A-share daily OHLCV data
python -m cogalpha.cli download-data \
    --config configs/real_data.example.yaml
```

**Expected output:** `data/ashare_daily.parquet` (or similar path configured in YAML).

**Verification:**
- Check file size > 1 GB.
- Check date range covers at least 5 years.
- Check stock count >= 5000.

---

## Phase 2: DeepSeek Dry-Run (Verified)

```bash
# Validate DeepSeek connectivity without consuming tokens
python -m cogalpha.cli run-real \
    --config configs/deepseek.example.yaml \
    --dry-run
```

**Status:** ✅ This command has been verified to work in the current environment.

---

## Phase 3: Real DeepSeek Evolution

```bash
# Execute real LLM-driven factor evolution
python -m cogalpha.cli run-evolution \
    --config configs/evolution.example.yaml \
    --provider deepseek
```

**Constraints (cost control):**
- `max_generations <= 3`
- `max_llm_calls <= 50`
- Estimated cost: ~$5–$15 USD at current DeepSeek pricing.

**Expected outputs:**
- `outputs/evolution/latest/final_factor_library.jsonl`
- Factor cards in `outputs/evolution/latest/factor_cards/`
- Lineage table in `outputs/evolution/latest/lineage_table.jsonl`
- Contamination guard report in `outputs/evolution/latest/contamination_report.json`

---

## Phase 4: Train-Period Evaluation

```bash
# Evaluate evolved factors on training-period data only
python -m cogalpha.cli evaluate-train \
    --config configs/real_train_evaluator.example.yaml \
    --candidates outputs/evolution/latest/final_factor_library.jsonl
```

**Expected outputs:**
- Train IC, rank IC, and turnover metrics per factor.
- Elite pool selection based on train metrics only.
- `outputs/train_eval/metrics.json`

---

## Phase 5: Independent Holdout Audit

```bash
# Run holdout audit on frozen factor library
python -m cogalpha.cli holdout-audit \
    --config configs/holdout_audit.example.yaml \
    --factor-library outputs/evolution/latest/final_factor_library.jsonl
```

**Critical constraint:** Holdout metrics must NOT be fed back into evolution. This is enforced by:
- Separate CLI command (not a flag on `run-evolution`).
- Frozen factor library (no mutations after train evaluation).
- ContaminationGuard verification of holdout output files.

**Expected outputs:**
- Holdout IC, rank IC, and turnover metrics per factor.
- `outputs/holdout_audit/metrics.json`
- `outputs/holdout_audit/audit_trail.json`

---

## Phase 6: Paper Report Generation

```bash
# Generate paper-ready tables and figures from real results
python -m cogalpha.cli paper-report \
    --config configs/paper_report.example.yaml
```

**Expected outputs:**
- Markdown tables for manuscript.
- Updated figures with real data (replacing placeholders).
- `paper_project/tables/` populated with real results.

---

## Security & Data Policy

### 1. API Key Management
- **NEVER** commit `DEEPSEEK_API_KEY` to Git.
- Store only in:
  - Local `.env` file (added to `.gitignore`)
  - Environment variables (e.g., `export DEEPSEEK_API_KEY=...`)
- The `.env` file is already in `.gitignore`.

### 2. Real Data Policy
- `data/ashare_daily.parquet` and any downloaded real data **must NOT** be committed to Git.
- The `data/` directory is already in `.gitignore`.
- Large data files should be stored in cloud storage or shared via secure file transfer, not GitHub.

### 3. Output & Cache Policy
- `outputs/`, `results/`, `logs/`, and `cache/` directories are already in `.gitignore`.
- These may contain intermediate results, logs, and cached LLM responses that should not be public.

### 4. Holdout Isolation
- Holdout results are written to a separate directory (`outputs/holdout_audit/`).
- The evolution process does not read from this directory.
- The contamination guard scans for any cross-reference between holdout and evolution outputs.

### 5. Placeholder Replacement Policy
- **Only** after real results are produced can placeholder tables and figures be replaced.
- Placeholder status must be clearly documented in commit messages and figure captions.
- Any submission to a journal must be based on real results, not synthetic or illustrative data.

### 6. Audit Trail Requirements
Every real execution must produce:
- **Manifest:** JSON file with run ID, timestamp, config, and data hash.
- **Factor Cards:** One card per factor with code, inputs, outputs, and parentage.
- **Lineage Table:** Complete genealogy of all evolved factors.
- **Audit Trail:** Log of every evaluation, selection, and rejection decision.
- **Contamination Guard Report:** Verification that no forbidden patterns exist.

---

## Rollback & Recovery

| Scenario | Recovery Action |
|----------|-----------------|
| API key expired / invalid | Renew key; re-run from Phase 3 |
| Data download incomplete | Re-run Phase 1; existing partial data will be overwritten |
| Evolution crashes mid-run | Resume from checkpoint (`outputs/evolution/latest/checkpoint/`) |
| Holdout audit detects contamination | Halt immediately; inspect contamination report; fix source; re-run from Phase 3 |

---

*Status: This plan is verified and ready for execution. The only blocker is the availability of DEEPSEEK_API_KEY and the AKShare data download environment.*
