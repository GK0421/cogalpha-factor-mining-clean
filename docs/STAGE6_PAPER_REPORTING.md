# Stage 6: Paper-Grade Reporting and Reproducibility Package

## Overview

Stage 6 implements the **paper-grade reporting and reproducibility package**—a read-only documentation layer that consumes artifacts from all previous stages and produces a comprehensive, reproducible research package. It does NOT modify evolution, train evaluation, or holdout logic. It does NOT call LLMs or read API keys.

## Architecture

```
PaperReportConfig (dataclass with all report flags)
         ↓
PaperReportBuilder (orchestrator)
         ↓
├── ExperimentLineage (provenance table)
├── FactorCard (per-factor docs)
├── ModelCard (LLM abstraction docs)
├── DataAuditCard (data quality docs)
├── LeakageAppendix (leakage controls)
├── NoFeedbackAppendix (no-feedback rule)
├── ReproducibilityReport (git, seeds, packages)
├── MethodologyReport (full methodology)
├── LimitationStatement (what we do NOT claim)
└── Master Index (navigation)
```

All outputs are written to `outputs/paper_reporting/<run_id>/` (git-ignored).

## Modules (`src/cogalpha/reporting/`)

| Module | Purpose |
|--------|---------|
| `paper_report_config.py` | Dataclass configuration for paper reporting |
| `experiment_lineage.py` | Lineage tracking table with stage, run_id, artifacts, git_commit, allowed/forbidden downstream |
| `factor_card.py` | Per-factor documentation card using FactorObject.to_dict() + holdout metrics (diagnostic) |
| `model_card.py` | LLM/model documentation card without performance claims |
| `data_audit_card.py` | Data quality audit card |
| `leakage_appendix.py` | Leakage detection and prevention documentation |
| `no_feedback_appendix.py` | No-feedback rule documentation |
| `reproducibility_report.py` | Environment, seeds, package versions, rerun instructions |
| `methodology_report.py` | Full methodology report covering all stages |
| `limitation_statement.py` | Explicit limitation and forbidden claims |
| `paper_report_builder.py` | Orchestrator that reads config and generates all reports |

## CLI (`src/cogalpha/cli/`)

| Module | Purpose |
|--------|---------|
| `paper_report.py` | `paper-report` CLI command |

## Config (`configs/`)

| File | Purpose |
|------|---------|
| `paper_report.example.yaml` | Example configuration |

## Key Principles

### 1. Read-Only

The reporting layer only reads artifacts. It never:
- Modifies the factor library
- Updates evolution state
- Changes train or holdout metrics
- Calls LLM APIs
- Reads API keys

### 2. Mandatory Disclaimers

Every report section includes disclaimers:
- Not investment advice
- No buy/sell recommendations
- Holdout metrics are diagnostic only
- Independent replication required

### 3. Forbidden Claims

The reporting system explicitly rejects:
- "stable alpha"
- "buy recommendation"
- "sell recommendation"
- "investment advice"
- "guaranteed return"
- "risk-free"

### 4. Reproducibility

Each report includes:
- Git commit hash
- Python version and platform
- Random seeds
- Package versions
- Artifact hashes
- Step-by-step rerun instructions

## CLI Usage

```bash
# Dry run (print config only)
python -m cogalpha.cli paper-report --dry-run

# Sample mode with synthetic data
python -m cogalpha.cli paper-report --sample --run-id demo_run

# With custom config
python -m cogalpha.cli paper-report --config configs/paper_report.example.yaml
```

## Output Artifacts

All written to `outputs/paper_reporting/<run_id>/`:

| File | Description |
|------|-------------|
| `index.md` | Master index with disclaimers and claim boundaries |
| `experiment_lineage.md` | Full provenance table |
| `factor_cards.md` | Per-factor documentation |
| `model_card.md` | LLM abstraction layer docs |
| `data_audit_card.md` | Data quality audit |
| `leakage_appendix.md` | Leakage controls |
| `no_feedback_appendix.md` | No-feedback rule |
| `reproducibility_report.md` | Environment and rerun instructions |
| `methodology_report.md` | Full methodology |
| `limitation_statement.md` | Limitations and forbidden claims |
| `paper_report_config.json` | Serialized config for this run |

## Test Coverage

Stage 6 adds **80+ tests** across 14 test files.

**Total suite target: >= 603 passed**

## Security

- No hardcoded API keys
- No `.env` or `config.yaml` committed
- No LLM calls in reporting layer
- No modification of core logic
- `outputs/` is git-ignored

## Limitations

- Reporting is documentation-only; it does not validate correctness
- Sample mode uses synthetic data with no real market meaning
- Artifact hashes are computed at reporting time, not end-to-end
- Independent replication is still required for any research claim

## References

- `docs/REPORTING_PROTOCOL.md`
- `docs/RESEARCH_CLAIM_BOUNDARIES.md`
- `docs/REPRODUCIBILITY_PACKAGE_GUIDE.md`
- `docs/HOLDOUT_PROTOCOL.md`
- `docs/NO_FEEDBACK_RULE.md`
