# Plan: Auditable LLM-Based Factor Discovery Paper

## Context
- Project: `cogalpha-factor-mining-clean` at `D:/workspace/cogalpha-factor-mining-clean`
- Version: 0.7.0-rc1
- Output: `D:/workspace/cogalpha-factor-mining-clean/paper_project/`

## Safety Rules
1. No real API keys in outputs.
2. No real A-share raw data in outputs.
3. No outputs/results/logs/cache in git.
4. No modification to v0.7.0-rc1 core logic.
5. No holdout feedback to evolution.
6. No investment advice.
7. No "stable alpha proven" claims.
8. No causal claims from engineering validation.
9. All results must be reproducible via commands, manifests, audit trails.

## Stages

### Stage 1: Environment & Project Understanding (COMPLETED)
- Verified project path exists.
- Read core modules: data/filters.py, universe.py, holdout_contract.py, contamination_guard.py, evolution_loop.py, factor_object.py, holdout_audit.py, openai_provider.py, paper_report_builder.py, evaluation_contract.py.
- Confirmed configs: real_train_evaluator.example.yaml, holdout_audit.example.yaml, rc_full_pipeline.example.yaml, paper_report.example.yaml, real_data.example.yaml.
- Created `paper_project/` directory tree.

### Stage 2: Parallel Generation (SUBAGENTS)
- **Agent_A (Writer_Manuscript)**: Generate full manuscript draft (01_manuscript_draft.md). Must include all 10 sections + appendices references. Must embed placeholder markers where real data is missing. Must follow all writing boundaries.
- **Agent_B (Analyst_Tables)**: Generate all 7 tables as CSVs + cover letter + highlights + README. Must use placeholder values where real data unavailable. Must include "[PLACEHOLDER]" markers.
- **Agent_C (Designer_Figures)**: Generate all 5 figures as SVG files. Must use black/white printable palette. Must use Times New Roman labels. Must embed diagram descriptions in SVG.
- **Agent_D (Analyst_Reports)**: Generate all report files (top_journal_readiness_review, journal_targeting, literature_gap, contribution_statement, identification_and_validity, reviewer_objection_response). Must be brutally honest about readiness. Must list 5 next steps.
- **Agent_E (Writer_Appendix)**: Generate all 5 appendix files (prompt templates, leakage tests, factor cards, robustness, reproducibility). Must reference actual project code. Must include placeholder markers.

### Stage 3: Integration & Validation (ORCHESTRATOR)
- Verify all files exist.
- Verify no forbidden claims present (grep scan).
- Verify all placeholders are marked.
- Generate final manifest (README_PAPER_PROJECT.md).
- Produce final 18-item summary report.

## Skills
- `report-writing` for manuscript structure
- `docx` for final Word conversion (if environment supports)
- `seaborn-visualization` for figure generation

## Data Reality
- AKShare data availability: UNKNOWN (must test).
- DeepSeek API availability: UNKNOWN (requires user config).
- All results default to PLACEHOLDER/SYNTHETIC unless explicitly confirmed real.
- No fabricated real data results.
