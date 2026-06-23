# Changelog

All notable changes to the CogAlpha factor mining framework are documented in this file.

## 0.7.0-rc1 — Release Candidate 1

### Summary

This is the first release candidate of CogAlpha, an end-to-end factor mining framework with strict train-holdout separation, no-feedback audit, and paper-grade reproducibility documentation.

### Stages Completed

#### Stage 1: MVP Scaffold
- Initial repository structure
- Core dataclasses and abstractions
- Basic CLI skeleton

#### Stage 2: Real Data + LLM Control
- A-share data loader with schema validation
- LLM provider abstraction (OpenAI, DeepSeek, Qwen)
- Prompt template system
- Mock provider for CI

#### Stage 3: Train-Only Evolution Engine
- FactorRanker with train-metrics-only
- ElitePool for top-factor retention
- ParentSelector with train-score-based selection
- EvolutionLoop with generation counter
- MutationOperator, CrossoverOperator, OffspringGenerator
- Checkpoint and audit export

#### Stage 4: Real A-Share Train Evaluator
- PanelSchemaValidator (OHLCV validation)
- Forward return computation with leakage prevention
- FactorExecutor sandbox (forbidden patterns stripped)
- Cross-sectional metrics (IC, RankIC, ICIR, t-stat)
- Group return analysis (quantile, long-short, monotonicity)
- Coverage, missing rate, turnover estimation
- Train-only contract enforcement
- CLI `evaluate-train` command

#### Stage 5: Independent Holdout Audit
- HoldoutContract (immutable train/holdout boundary)
- FrozenFactorLibrary (immutable, hash-verified)
- HoldoutEvaluator (holdout-period-only evaluation)
- ContaminationGuard (verifies no feedback to evolution)
- HoldoutAudit (end-to-end orchestrator with artifact export)
- HoldoutReport (diagnostic report with mandatory disclaimers)
- No-feedback rule enforcement

#### Stage 6: Paper-Grade Reporting
- Methodology report (full pipeline documentation)
- Factor card (per-factor documentation)
- Model card (LLM abstraction documentation)
- Data audit card (data quality documentation)
- Leakage control appendix
- No-feedback appendix
- Reproducibility report (git, seeds, packages, rerun instructions)
- Experiment lineage (provenance tracking)
- Limitation statement (explicit forbidden claims)
- Paper report builder (orchestrator)

#### Stage 7: Release Candidate
- RC CLI (`rc-check`, `rc-manifest`)
- RC configuration
- Full pipeline dry-run validation
- Documentation consistency audit
- Final security audit
- Final reproducibility checklist
- Release candidate manifest

### Security & Compliance

- No hardcoded API keys
- All API key references use environment variable placeholders
- `outputs/`, `data/`, `results/`, `logs/`, `cache/` are git-ignored
- No real data committed
- No investment advice in any output
- No "stable alpha" claims
- Holdout metrics are diagnostic only
- No feedback from holdout to evolution

### Known Limitations

- Synthetic data used for CI (real data requires manual setup)
- No transaction cost modeling
- No liquidity/capacity modeling
- No real-time market microstructure
- Multiple testing risk not corrected
- Survivorship bias may exist depending on data source
- Results are engineering validation, not empirical proof
- Not investment advice

### Not in This Release

- Real-time factor monitoring
- Live trading integration
- Automated backtest engine
- Risk parity / portfolio optimization
- Multi-asset class support
- Cloud deployment automation

## Future Versions

### 0.8.0 (planned)
- Real A-share data pipeline with AKShare integration
- Automated backtest engine
- Risk factor model integration
- Portfolio construction layer

### 1.0.0 (planned)
- Production-ready release with full documentation
- Docker containerization
- CI/CD pipeline
- Community contribution guidelines
