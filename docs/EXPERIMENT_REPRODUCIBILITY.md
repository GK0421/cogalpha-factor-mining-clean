# Experiment Reproducibility Guide

> **Disclaimer**: 本结果仅为工程验证和研究探索，不构成投资建议。

This document explains how to reproduce a CogAlpha experiment run and the limitations of reproducibility when using LLM-based generation.

---

## 1. Reproducing an Experiment Using `run_id` and `manifest.json`

Every experiment run produces a unique `run_id` and a `manifest.json` file. To reproduce a run:

### Step 1: Locate the run directory

```bash
python -m cogalpha.cli list-runs
```

Find the `run_id` you want to reproduce (e.g., `20240620_143052`).

### Step 2: Inspect the manifest

```bash
python -m cogalpha.cli audit-run --run-id 20240620_143052
```

The manifest contains:

```json
{
  "run_id": "20240620_143052",
  "timestamp": "2024-06-20T14:30:52+00:00",
  "config_hash": "a1b2c3d4...",
  "data_hash": "e5f6g7h8...",
  "git_commit": "abc1234...",
  "random_seed": 42,
  "data_source": "akshare",
  "provider": "deepseek",
  "num_factors_requested": 8,
  ...
}
```

### Step 3: Verify your environment

1. **Git commit**: Ensure your working tree is at the same commit:
   ```bash
   git checkout abc1234
   ```

2. **Config hash**: Compare your current config hash:
   ```python
   from cogalpha.experiments.runner import ExperimentRunner
   from cogalpha.config import load_config

   config = load_config("configs/real_data.yaml")
   runner = ExperimentRunner(config)
   print(runner._config_hash())  # Should match manifest["config_hash"]
   ```

3. **Data hash**: Ensure the data file has not changed:
   ```python
   import pandas as pd
   df = pd.read_parquet("data/ashare_daily.parquet")
   print(runner._data_hash(df))  # Should match manifest["data_hash"]
   ```

### Step 4: Re-run with the same parameters

```bash
python -m cogalpha.cli run-real \
  --config configs/real_data.yaml \
  --run-id 20240620_143052_repro \
  --seed 42
```

---

## 2. Random Seed Setting

The `ExperimentRunner.set_seed(seed)` method sets:

- `numpy.random.seed(seed)` — controls synthetic data generation and any NumPy-based sampling
- `random.seed(seed)` — controls agent selection, mode selection, and leakage-detection sampling

### Why set a seed?

- Ensures deterministic data sampling when generating synthetic data
- Ensures the same sequence of agents and modes are selected during factor generation
- Makes leakage-detection trials reproducible

### Limitations

- Setting a seed does **not** control LLM output randomness (see Section 6).
- If the data file changes (e.g., new daily data is appended), the data hash will differ and the run is no longer exactly reproducible.

---

## 3. Config Hash for Verification

The `config_hash` is a SHA-256 digest of the serialized config object (with API keys redacted). It captures:

- Data source, path, date ranges, and symbols
- LLM provider, model, temperature, max_tokens
- Evolution parameters (population size, mutation rate, etc.)
- Agent configuration

If **any** of these values change, the config hash changes, indicating the run is not identical.

---

## 4. Data Hash for Verification

The `data_hash` is a SHA-256 digest of:

- DataFrame shape (`n_rows`, `n_columns`)
- Column names
- First 5 rows and last 5 rows of the data

This is a lightweight fingerprint. It does **not** hash the entire dataset (for performance reasons), but it is sensitive to:

- Different symbols
- Different date ranges
- Missing rows or columns
- Significant data changes at the head or tail

If you need a full-file hash, compute it separately:

```bash
sha256sum data/ashare_daily.parquet
```

---

## 5. Git Commit Tracking

The manifest records the current Git commit hash. This helps you reproduce:

- The exact code version used
- The prompt templates at that commit
- The factor parser, evaluator, and leakage-detector logic

### Best practice

Always commit your code **before** starting an important experiment:

```bash
git add -A
git commit -m "experiment: baseline deepseek run"
python -m cogalpha.cli run-real --config configs/real_data.yaml --run-id baseline
```

---

## 6. LLM Generation Has Inherent Randomness

> **Important**: Even with the same random seed, config hash, data hash, and Git commit, **LLM-generated factors will likely differ between runs**.

### Why?

- The LLM (DeepSeek, OpenAI, etc.) uses its own internal random sampling (`temperature`, `top_p`, etc.).
- These providers do **not** expose a way to set a deterministic seed for text generation.
- API behavior, model updates, and system prompts may change over time.

### What this means

| Aspect | Reproducible? | Notes |
|--------|---------------|-------|
| Data loading | ✅ Yes | Deterministic with same file and seed |
| Agent/mode selection | ✅ Yes | Deterministic with same seed |
| Factor evaluation | ✅ Yes | Deterministic with same data and code |
| **LLM text generation** | ❌ No | Inherent stochasticity; temperature only controls diversity |
| Cache hits | ✅ Yes | If the exact same prompt was cached, the response is deterministic |

### Mitigation strategies

1. **Use caching**: The `ExperimentRunner` caches LLM responses by prompt hash. If you re-run the exact same prompts, cached responses are reused.
2. **Save elite prompts**: Store the prompt audit (`prompt_audit.jsonl`) and reuse successful prompts in future runs.
3. **Version your model**: Pin the model name and provider version in `config.yaml` to reduce drift.

---

## 7. Reproducibility Checklist

Before claiming a run is "reproduced", verify:

- [ ] Same Git commit (`git rev-parse HEAD` matches manifest)
- [ ] Same config hash (`runner._config_hash()` matches manifest)
- [ ] Same data hash (`runner._data_hash(df)` matches manifest)
- [ ] Same random seed passed via `--seed`
- [ ] LLM cache directory is preserved (or exact same prompts are used)
- [ ] You acknowledge that LLM outputs may still differ

---

## 8. Summary

Reproducibility in CogAlpha is **partial**:

- The **pipeline** (data loading, parsing, evaluation, reporting) is fully reproducible.
- The **LLM generation** step is stochastic by design.
- Use manifests, hashes, seeds, and Git commits to track and verify everything else.

For questions or issues, refer to `docs/STAGE2_REAL_DATA_GUIDE.md` and `docs/DATA_POLICY.md`.

---

*Last updated: 2024-06*
