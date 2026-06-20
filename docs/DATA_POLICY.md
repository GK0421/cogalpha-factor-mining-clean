# Data Policy

> **Disclaimer**: 本结果仅为工程验证和研究探索，不构成投资建议。

This document describes the data handling and privacy policy for the CogAlpha factor mining project.

---

## 1. Data Directory (`data/`)

All raw, intermediate, and processed data files are stored in the `data/` directory.

- **What goes here**: Parquet files, CSVs, HDF5 files, and pickles containing market data.
- **Git policy**: The entire `data/` directory is excluded from version control via `.gitignore`.
  - Exception: `data/.gitkeep` is committed so that the directory itself exists in a fresh clone.
- **Why**: Data files are large and often contain licensed or sensitive market information. They must not be committed to the repository.

### Example `.gitignore` entries

```gitignore
# Data & results (large files)
data/*.parquet
data/*.h5
data/*.csv
data/*.pkl
results/*
logs/*
!data/.gitkeep
!results/.gitkeep
!results/final_factor_library/.gitkeep
```

---

## 2. Results Directory (`results/`)

All experiment outputs, reports, cache files, and model artifacts are stored in the `results/` directory.

- **What goes here**: Experiment manifests, factor reports, leakage audits, prompt audits, LLM response caches, and elite factor libraries.
- **Git policy**: The entire `results/` directory is excluded from version control via `.gitignore`.
  - Exception: `.gitkeep` files and small sample reports in `results/final_factor_library/` may be committed for demonstration purposes.

### Example structure (local only)

```
results/
├── cache/
│   └── <hash>.json          # LLM response cache (never commit)
├── experiments/
│   └── <run_id>/
│       ├── manifest.json
│       ├── factor_audit_report.md
│       ├── leakage_report.md
│       └── prompt_audit.jsonl
└── final_factor_library/
    ├── .gitkeep
    ├── factor_report.md       # Small sample report (OK to commit)
    └── factor_metrics.csv
```

---

## 3. Real Data Must Not Be Shared Publicly

- **Real A-share market data** downloaded via AKShare or any other data provider is subject to the terms of service of that provider.
- **Do not** upload real data to public GitHub repositories, cloud storage, or messaging platforms.
- **Do not** include real data in Docker images, CI artifacts, or email attachments.
- If you need to share an experiment with collaborators, share only:
  - The `manifest.json` (contains metadata and hashes, no raw data)
  - The `config.yaml` (with API keys removed)
  - The `factor_audit_report.md` and `leakage_report.md`

---

## 4. Synthetic Data for CI and Testing

- **Synthetic data** is generated on-the-fly by `generate_synthetic_ohlcv()` and is used for:
  - Continuous integration (CI) pipelines
  - Unit tests and smoke tests
  - Local development and debugging
- Synthetic data contains no real market information and is safe to commit or share in small sample files.

---

## 5. API Key Security

- **Never** hardcode API keys in Python files, notebooks, or config files that are tracked by git.
- Use environment variables (e.g., `DEEPSEEK_API_KEY`) or a `.env` file.
- `.env` and `config.yaml` are already listed in `.gitignore`.
- All audit writers (`AuditReportWriter`) automatically redact fields containing `api_key` before saving to disk.

---

## 6. Compliance Checklist

Before committing code, verify:

- [ ] No `.parquet`, `.csv`, or `.h5` files are staged in `data/`
- [ ] No experiment cache or result files are staged in `results/`
- [ ] No `.env` file is staged
- [ ] No `config.yaml` with real API keys is staged
- [ ] Any committed sample reports are based on **synthetic data only**

---

## 7. Reporting Violations

If you accidentally commit real data or an API key:

1. **Immediately** rotate the exposed API key.
2. Use `git filter-repo` or `BFG Repo-Cleaner` to remove the file from git history.
3. Force-push the cleaned history if the repository is private, or contact the repository owner if it is public.

---

*Last updated: 2024-06*
