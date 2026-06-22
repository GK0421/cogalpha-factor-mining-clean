# Stage 2 Real Data Guide

> **Disclaimer**: 本结果仅为工程验证和研究探索，不构成投资建议。

This guide covers how to run the CogAlpha factor mining pipeline with **real A-share market data** and a **real LLM provider** (DeepSeek).

---

## 1. Prerequisites

- Python 3.10+
- Installed dependencies: `pip install -r requirements.txt`
- Optional: `akshare` for real data download (`pip install akshare`)
- A valid `DEEPSEEK_API_KEY` set in your environment or `.env` file

---

## 2. Download Real A-Share Data

Use the built-in CLI command to download historical OHLCV data via AKShare:

```bash
python -m cogalpha.cli download-data --config configs/real_data.yaml
```

What this does:
- Reads `data.path`, `data.train_start`, `data.test_end`, `data.symbols`, and `data.adjust` from your config
- Fetches daily data from AKShare for the requested symbols and date range
- Saves the result as a Parquet file to `data/ashare_daily.parquet`

If you want to fetch **all A-share stocks** (slow), leave `symbols` empty in the config.

### Example output

```
Downloading real A-share data via AKShare...
Saved 1,234,567 rows to data/ashare_daily.parquet
```

---

## 3. Configure `configs/real_data.example.yaml`

Create a copy of `config.example.yaml` named `configs/real_data.yaml` (or any name you prefer) and update the following sections:

```yaml
api:
  provider: "deepseek"
  deepseek:
    api_key: "${DEEPSEEK_API_KEY}"
    base_url: "https://api.deepseek.com/v1"
    model: "deepseek-chat"
    max_concurrent_requests: 5
    max_tokens: 2048
    timeout: 60
    temperature: 0.7

data:
  source: "akshare"
  path: "./data/ashare_daily.parquet"
  train_start: "2011-01-01"
  train_end: "2019-12-31"
  test_start: "2020-01-01"
  test_end: "2025-12-31"
  symbols: ["000001", "000002", "000333"]  # Example: real stock codes
  adjust: "qfq"  # 前复权 (pre-adjusted)

evolution:
  initial_population_size: 8
  # ... other params
```

**Important:**
- Never commit `config.yaml` or `.env` to git. They are listed in `.gitignore`.
- Always use environment variable placeholders like `${DEEPSEEK_API_KEY}` instead of hardcoding keys.

---

## 4. Run the Real DeepSeek Pipeline

### Full run

```bash
python -m cogalpha.cli run-real --config configs/real_data.yaml
```

This will:
1. Load the real A-share data from `data/ashare_daily.parquet`
2. Create an experiment manifest with config hash, data hash, and git commit
3. Generate factors via the DeepSeek API (with caching)
4. Parse, quality-check, leakage-check, and evaluate all factors
5. Save all reports to `results/experiments/<run_id>/`

### With a custom run ID

```bash
python -m cogalpha.cli run-real --config configs/real_data.yaml --run-id my_experiment_2024
```

### With a fixed random seed

```bash
python -m cogalpha.cli run-real --config configs/real_data.yaml --seed 42
```

Setting a seed improves reproducibility for the data-sampling and agent-selection steps, but **LLM generation still has inherent randomness** even with the same seed.

---

## 5. Dry-Run Mode (Preview Prompts Without Calling API)

Before spending API credits, you can preview the prompts that will be sent to the LLM:

```bash
python -m cogalpha.cli run-real --config configs/real_data.yaml --dry-run
```

What happens in dry-run mode:
- All prompts are rendered and saved to `results/experiments/<run_id>/prompt_audit.jsonl`
- The manifest is created and saved
- **No API calls are made**
- You can inspect the prompts to verify they look correct

---

## 6. Data Filtering Pipeline

When working with real A-share data, the following filters are applied (or recommended) before factor evaluation:

| Filter | Purpose | Implementation |
|--------|---------|----------------|
| **ST removal** | Exclude special-treatment (ST/*ST) stocks to avoid abnormal price behavior | Post-download filtering by stock list |
| **New listing removal** | Remove stocks listed less than N days ago (e.g., 60 days) to avoid IPO volatility | Filter by first appearance date in the dataset |
| **Suspension handling** | Exclude days where a stock is suspended (zero volume) | Drop rows with `volume == 0` or `close == NaN` |
| **Adjust type** | Use `"qfq"` (前复权) to keep price continuity across splits and dividends | Set in `data.adjust` config |

You can apply these filters manually after downloading data, or extend `akshare_loader.py` to include them automatically.

### Example manual filtering

```python
import pandas as pd

df = pd.read_parquet("data/ashare_daily.parquet")

# Remove zero-volume days (suspensions)
df = df[df["volume"] > 0]

# Remove ST stocks (requires a separate ST stock list)
# st_list = ak.stock_zh_a_st_em()["代码"].tolist()
# df = df[~df.index.get_level_values("symbol").isin(st_list)]

# Save filtered
df.to_parquet("data/ashare_daily_filtered.parquet")
```

---

## 7. Where Results Are Saved

Each experiment run creates a dedicated directory under `results/experiments/<run_id>/`.

Example structure:

```
results/experiments/
└── 20240620_143052/
    ├── manifest.json               # Experiment metadata, hashes, git commit
    ├── data_quality_report.md      # OHLCV validation and missing-value summary
    ├── factor_audit_report.md      # All factors with status, metrics, and errors
    ├── leakage_report.md           # Per-factor leakage status
    └── prompt_audit.jsonl          # JSON Lines of every rendered prompt
```

### Viewing a run

```bash
python -m cogalpha.cli audit-run --run-id 20240620_143052
```

### Listing all runs

```bash
python -m cogalpha.cli list-runs
```

---

## 8. Troubleshooting

| Issue | Solution |
|-------|----------|
| `DEEPSEEK_API_KEY not set` | Export the key: `export DEEPSEEK_API_KEY=sk-...` or add it to `.env` |
| `akshare is required` | `pip install akshare` |
| `No data fetched` | Check date format (must be `YYYYMMDD`) and ensure symbols are valid |
| Slow download | Limit `symbols` to a subset instead of fetching all A-share stocks |
| High API cost | Use `--dry-run` first, then reduce `initial_population_size` in config |

---

## 9. Next Steps

- Review `docs/EXPERIMENT_REPRODUCIBILITY.md` for how to reproduce a run exactly.
- Review `docs/DATA_POLICY.md` for how to handle and share data safely.
- Iterate on prompts and config parameters to improve factor quality.
