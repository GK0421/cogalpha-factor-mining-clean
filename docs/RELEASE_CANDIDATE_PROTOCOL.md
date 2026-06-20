# Release Candidate Protocol

## Purpose

This document defines the release candidate (RC) process for the CogAlpha factor mining framework. The RC stage ensures that all prior stages are integrated, documented, and reproducible before any claim of completeness is made.

## RC Principles

1. **No new algorithms** — The RC stage does not add new factor generation, evolution, or evaluation mechanisms.
2. **No core logic changes** — The RC stage does not modify Stage 3–6 decision logic.
3. **Integration validation** — The RC stage verifies that all components can be imported, configured, and executed in dry-run or sample mode.
4. **Documentation consistency** — The RC stage audits all documentation against the actual code.
5. **Security audit** — The RC stage confirms no real API keys, no real data, and no investment advice are committed.

## RC Checklist

### 1. Code Integrity

- [ ] All source modules compile without errors (`python -m compileall src`)
- [ ] All tests pass (`pytest tests/`)
- [ ] No core logic modifications in evolution, evaluation, or holdout modules
- [ ] No new dependencies introduced without documentation

### 2. CLI Validation

- [ ] All CLI commands are registered and importable
- [ ] Dry-run mode works for all major commands
- [ ] Sample mode works for all major commands
- [ ] No CLI command requires real API key in CI

### 3. Documentation Consistency

- [ ] README.md reflects current architecture
- [ ] All CLI commands documented in docs/CLI_COMMAND_REFERENCE.md
- [ ] All config paths documented exist
- [ ] All sample_data paths documented exist
- [ ] No real API keys in documentation
- [ ] No positive investment advice in documentation
- [ ] No "stable alpha proven" claims in documentation

### 4. Security Audit

- [ ] `git grep "sk-"` shows only test fixtures and redaction logic
- [ ] `git grep "DEEPSEEK_API_KEY="` shows no hardcoded keys
- [ ] No `.env` or `config.yaml` tracked by Git
- [ ] No `data/`, `outputs/`, `results/`, `logs/`, `cache/` tracked by Git
- [ ] No temp files, cache files, or binary data tracked by Git

### 5. Reproducibility

- [ ] `VERSION` file exists and is consistent with `CHANGELOG.md`
- [ ] `CHANGELOG.md` covers all stages
- [ ] All sample data is deterministic (fixed seeds)
- [ ] CI uses only mock/synthetic providers
- [ ] Rerun instructions are documented

### 6. Release Candidate Status

- [ ] RC manifest is generated successfully
- [ ] RC manifest includes all required fields
- [ ] RC manifest does not contain real API keys
- [ ] RC manifest declares `engineering_validation_only`

## RC Commands

```bash
# Dry-run check (verifies config, imports, sample_data, no tracked secrets)
python -m cogalpha.cli rc-check --config configs/rc_full_pipeline.example.yaml --dry-run

# Sample run (runs synthetic pipeline)
python -m cogalpha.cli rc-check --config configs/rc_full_pipeline.example.yaml --sample

# Generate manifest
python -m cogalpha.cli rc-manifest --config configs/rc_full_pipeline.example.yaml
```

## RC Output

All RC artifacts are written to `outputs/release_candidate/<run_id>/`:

| Artifact | Description |
|----------|-------------|
| `release_candidate_manifest.json` | Full RC manifest |
| `rc_check_report.md` | RC check results |
| `cli_validation_report.md` | CLI command validation |
| `docs_consistency_report.md` | Documentation consistency audit |
| `security_audit_report.md` | Security scan summary |
| `repository_hygiene_report.md` | Repository cleanliness check |

## Release Criteria

The RC is approved when:

1. All tests pass (≥ 670 passed, reasonable skips)
2. Compileall passes
3. No tracked secrets or real data
4. No investment advice or alpha claims
5. Documentation is consistent with code
6. RC manifest is generated successfully
7. No holdout feedback into evolution

## Post-RC Actions

1. Create GitHub PR from `release/stage7-rc` to `main`
2. Tag `v0.7.0-rc1` if approved
3. Do NOT merge to main without review
4. Do NOT claim production readiness
