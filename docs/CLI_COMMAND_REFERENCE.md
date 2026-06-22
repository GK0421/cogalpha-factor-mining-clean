# CLI Command Reference

## Available Commands

### 1. `run-mvp` (Stage 1)

```bash
python -m cogalpha.cli run-mvp --config config.example.yaml
```

Runs the MVP scaffold. May not be available in all versions.

**Flags:**
- `--config`: Path to config file

### 2. `run-real` (Stage 2)

```bash
python -m cogalpha.cli run-real --config configs/deepseek.example.yaml --dry-run
```

Runs real data + LLM control pipeline.

**Flags:**
- `--config`: Path to config file
- `--dry-run`: Check config without executing

### 3. `run-evolution` (Stage 3)

```bash
python -m cogalpha.cli run-evolution --config configs/evolution.example.yaml --provider mock
```

Runs the train-only evolution engine.

**Flags:**
- `--config`: Path to config file
- `--provider`: LLM provider (`mock`, `deepseek`, `openai`, `qwen`)
- `--dry-run`: Check config without executing

### 4. `evaluate-train` (Stage 4)

```bash
python -m cogalpha.cli evaluate-train --config configs/real_train_evaluator.example.yaml --synthetic
```

Evaluates factors on train data only.

**Flags:**
- `--config`: Path to config file
- `--synthetic`: Use synthetic panel data
- `--dry-run`: Check config without executing
- `--candidates`: Path to candidate JSON file
- `--output`: Output directory

### 5. `holdout-audit` (Stage 5)

```bash
python -m cogalpha.cli holdout-audit --config configs/holdout_audit.example.yaml --synthetic
```

Runs independent holdout audit (no feedback).

**Flags:**
- `--config`: Path to config file
- `--synthetic`: Use synthetic panel data
- `--dry-run`: Check config without executing
- `--factor-library`: Path to factor library JSON
- `--output`: Output directory

**Important:** Holdout results are diagnostic only. Do not use them for factor selection.

### 6. `paper-report` (Stage 6)

```bash
python -m cogalpha.cli paper-report --config configs/paper_report.example.yaml --sample
```

Generates paper-grade reporting package.

**Flags:**
- `--config`: Path to config file
- `--sample`: Use sample data and synthetic runs
- `--dry-run`: Check config without executing
- `--output`: Output directory

### 7. `rc-check` (Stage 7)

```bash
python -m cogalpha.cli rc-check --config configs/rc_full_pipeline.example.yaml --dry-run
```

Runs release candidate checks.

**Flags:**
- `--config`: Path to config file
- `--dry-run`: Check config and imports only
- `--sample`: Run synthetic full pipeline
- `--output`: Output directory

### 8. `rc-manifest` (Stage 7)

```bash
python -m cogalpha.cli rc-manifest --config configs/rc_full_pipeline.example.yaml
```

Generates release candidate manifest.

**Flags:**
- `--config`: Path to config file
- `--output`: Output directory

## CI-Safe Commands

The following commands work in CI without real data or API keys:

```bash
python -m cogalpha.cli run-evolution --config configs/evolution.example.yaml --provider mock
python -m cogalpha.cli evaluate-train --config configs/real_train_evaluator.example.yaml --synthetic
python -m cogalpha.cli holdout-audit --config configs/holdout_audit.example.yaml --synthetic
python -m cogalpha.cli paper-report --config configs/paper_report.example.yaml --sample
python -m cogalpha.cli rc-check --config configs/rc_full_pipeline.example.yaml --sample
```

## Commands Requiring Real Data/Key

```bash
# Requires DEEPSEEK_API_KEY
python -m cogalpha.cli run-evolution --config configs/evolution.example.yaml --provider deepseek

# Requires data/ashare_daily.parquet
python -m cogalpha.cli evaluate-train --config configs/real_train_evaluator.example.yaml
python -m cogalpha.cli holdout-audit --config configs/holdout_audit.example.yaml
```

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Config error or missing input |
| 2 | Execution error |

## Common Flags

| Flag | Description |
|------|-------------|
| `--config` | Path to YAML configuration file |
| `--dry-run` | Validate without executing |
| `--sample` | Use synthetic/sample data |
| `--synthetic` | Use synthetic data |
| `--output` | Output directory path |
| `--provider` | LLM provider (`mock`, `deepseek`, `openai`, `qwen`) |

## Notes

- All CLI commands support `--help` for detailed flag descriptions
- Commands that write files use `outputs/` as the default root
- `outputs/` is git-ignored; generated files are not committed
- For CI, always use `--sample`, `--synthetic`, or `--dry-run`
- For manual runs with real data, set `DEEPSEEK_API_KEY` and provide `data/ashare_daily.parquet`
