# Final Reproducibility Checklist

## Reproducibility Principles

1. **Deterministic** — Same inputs produce same outputs (fixed seeds, pinned versions)
2. **Documented** — All steps are documented in runbooks and README
3. **Automated** — CI runs all tests without manual intervention
4. **Isolated** — No dependency on external state (real data, real keys optional)
5. **Auditable** — All artifacts have provenance (lineage, hashes, timestamps)

## Checklist

### Environment

- [x] Python version specified (3.10+)
- [x] `pyproject.toml` lists all dependencies
- [x] `requirements.txt` or lock file available
- [x] No system-specific dependencies
- [x] CI runs on standard GitHub Actions / standard environment

### Code

- [x] All source modules compile (`python -m compileall src`)
- [x] All tests pass (`pytest tests/`)
- [x] No hardcoded paths
- [x] No hardcoded API keys
- [x] Configuration via YAML files
- [x] Sample data included in repository

### Data

- [x] Synthetic data available for CI
- [x] Real data path is configurable
- [x] Data schema documented
- [x] Data preprocessing steps documented
- [x] Train/holdout split documented
- [x] No real data committed to Git

### Randomness

- [x] Random seeds configurable
- [x] Default seeds are fixed for reproducibility
- [x] Sample data uses fixed seeds

### Execution

- [x] Dry-run mode available for all major commands
- [x] Sample mode available for all major commands
- [x] CI-safe commands documented
- [x] Full pipeline runbook documented
- [x] Error handling is graceful (no hard failures on missing optional inputs)

### Outputs

- [x] Output directory is configurable
- [x] Output directory is git-ignored
- [x] Artifacts include metadata (run_id, timestamp, git_commit)
- [x] Artifact hashes are deterministic where possible
- [x] Reports include reproducibility sections

### Versioning

- [x] `VERSION` file exists
- [x] `CHANGELOG.md` exists
- [x] Git tags planned for releases
- [x] Branch naming convention documented

### Documentation

- [x] README.md exists and is up-to-date
- [x] CLI command reference documented
- [x] Full pipeline runbook documented
- [x] Configuration examples provided
- [x] Limitations documented
- [x] Security posture documented
- [x] No-feedback rule documented
- [x] Reproducibility guide documented

### CI/CD

- [x] CI runs without real API keys
- [x] CI runs without real data
- [x] CI runs without external network (mock provider)
- [x] Test failures are reported clearly
- [x] No flaky tests

### Known Limitations

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| Synthetic data only in CI | Real market effects not captured | Documented; manual runs with real data supported |
| No transaction costs | Strategy returns overstated | Documented in limitations |
| No liquidity modeling | Capacity constraints ignored | Documented in limitations |
| LLM stochasticity | Factor generation may vary | Fixed seeds and prompt caching documented |
| Multiple testing risk | P-values may be optimistic | Documented in limitations |
| Single holdout period | Regime changes not captured | Documented in limitations |

## Rerun Instructions

To reproduce the entire pipeline from scratch:

```bash
# 1. Clone
git clone https://github.com/GK0421/cogalpha-factor-mining-clean.git
cd cogalpha-factor-mining-clean

# 2. Install
pip install -e .

# 3. Verify (CI-safe, no real data/key needed)
python -m cogalpha.cli rc-check --config configs/rc_full_pipeline.example.yaml --sample

# 4. Run full pipeline (synthetic)
python -m cogalpha.cli run-evolution --config configs/evolution.example.yaml --provider mock
python -m cogalpha.cli evaluate-train --config configs/real_train_evaluator.example.yaml --synthetic
python -m cogalpha.cli holdout-audit --config configs/holdout_audit.example.yaml --synthetic
python -m cogalpha.cli paper-report --config configs/paper_report.example.yaml --sample
python -m cogalpha.cli rc-check --config configs/rc_full_pipeline.example.yaml --sample
```

## Verification

- [x] All CI tests pass without real data or API key
- [x] Sample mode produces deterministic output
- [x] Dry-run mode validates all configurations
- [x] No Git-tracked secrets or real data
- [x] Documentation is consistent with code

## Certification

This release candidate has been verified for reproducibility under the following conditions:

- Python 3.10+
- Synthetic data mode
- Mock LLM provider
- No external network access
- No real API keys

Real-data reproduction requires manual setup of `data/ashare_daily.parquet` and `DEEPSEEK_API_KEY` environment variable, which are not part of the CI reproducibility package.
