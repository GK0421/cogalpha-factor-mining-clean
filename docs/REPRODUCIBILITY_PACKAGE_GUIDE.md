# Reproducibility Package Guide

## Purpose

This guide explains how to use the CogAlpha reproducibility package to independently replicate the documented methodology.

## Prerequisites

- Python 3.10+
- Git
- 4GB+ RAM
- Internet connection (for AKShare data download only)

## Step 1: Clone and Checkout

```bash
git clone <repository-url>
cd cogalpha-factor-mining
git checkout <git-commit-hash>
```

The git commit hash is recorded in `reproducibility_report.md`.

## Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

Key dependencies:
- numpy
- pandas
- pydantic
- pyyaml

## Step 3: Set Random Seeds

Set seeds to match the documented values:

```python
import numpy as np
import random

np.random.seed(42)
random.seed(42)
```

Seeds are recorded in `paper_report_config.json`.

## Step 4: Run the Pipeline

### Sample Mode (Synthetic Data)

```bash
python -m cogalpha.cli paper-report --sample --run-id replication_run
```

### Full Pipeline (Real Data + LLM)

```bash
python -m cogalpha.cli run-real --config configs/config.example.yaml --run-id replication_run
```

## Step 5: Verify Artifact Hashes

After running, compare artifact hashes with the values in `reproducibility_report.md`:

```bash
python -c "import json; print(json.load(open('outputs/paper_reporting/replication_run/paper_report_config.json'))['git_commit'])"
```

## Step 6: Run Holdout Audit Independently

```bash
python -m cogalpha.cli holdout-audit --factor-library results/final_factor_library/elite_factors.json --synthetic
```

Compare the contamination guard result with the original report.

## Step 7: Compare Outputs

Key files to compare:
- `factor_cards.md` — factor descriptions and metrics
- `holdout_metrics.csv` — diagnostic holdout statistics
- `contamination_guard_report.md` — no-feedback verification
- `limitation_statement.md` — explicit limitations

## Known Sources of Variability

Even with identical seeds, the following may differ:
- Hardware (CPU vs GPU)
- Operating system
- Dependency minor versions
- LLM provider API changes (if using real LLM)
- AKShare data updates (if using real data)

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Missing config | Copy `configs/*.example.yaml` to `configs/*.yaml` |
| Missing data | Run `python -m cogalpha.cli download-data --config configs/config.example.yaml` |
| API key error | Use `--sample` or set environment variables |
| Hash mismatch | Check dependency versions and seeds |

## Support

For questions about reproducibility, consult:
- `docs/STAGE6_PAPER_REPORTING.md`
- `docs/REPORTING_PROTOCOL.md`
- `docs/RESEARCH_CLAIM_BOUNDARIES.md`

## Disclaimer

This guide is for research reproducibility only. It does not guarantee identical results across environments. Independent verification is required. This is not investment advice.
