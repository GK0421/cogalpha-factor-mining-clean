# Reporting Protocol

## Purpose

This document defines the protocol for generating paper-grade reports in the CogAlpha framework. All reporting must adhere to these rules to maintain research integrity and reproducibility.

## 1. Read-Only Principle

The reporting layer (`src/cogalpha/reporting/`) is **strictly read-only** with respect to:
- Factor libraries
- Evolution state
- Train evaluation results
- Holdout audit results
- Configuration files

Reporting modules may **only**:
- Read existing artifacts
- Generate markdown documentation
- Write to `outputs/paper_reporting/<run_id>/`
- Compute derived statistics for documentation

## 2. Output Directory

All reports are written to:
```
outputs/paper_reporting/<run_id>/
```

This directory is git-ignored by default. Reports must never be committed to the repository.

## 3. Mandatory Disclaimers

Every report file must include at least one of the following disclaimers:

- "This report is for research reproducibility and documentation only."
- "This is not investment advice."
- "No buy or sell recommendations are made."
- "Holdout metrics are diagnostic only and must not be used for selection."
- "Independent replication is required before any research claim."

## 4. Forbidden Content

Reports must never contain:
- Investment advice
- Buy/sell/hold recommendations
- "Stable alpha" claims
- Guaranteed return claims
- Risk-free strategy claims
- Unvalidated performance claims
- Real API keys or secrets

## 5. Report Structure

Each report module must implement a `.to_markdown()` method that returns a markdown string.

The `PaperReportBuilder` orchestrates all modules and writes them to the output directory.

## 6. Factor Cards

Factor cards must:
- Use `FactorObject.to_dict()` for core data
- Include train metrics as "In-Sample"
- Include holdout metrics as "Diagnostic Only"
- Include code hash for verification
- Not claim predictive ability

## 7. Model Card

Model cards must:
- Describe the LLM abstraction layer interface
- Not claim performance superiority
- Include intended use and limitations
- List ethical considerations

## 8. Reproducibility

Reproducibility reports must include:
- Git commit hash
- Python version and platform
- All random seeds
- Key package versions
- Artifact hashes
- Step-by-step rerun instructions

## 9. Sample Mode

When `sample_mode=True`:
- Use synthetic data
- Use sample factor library
- Clearly label all outputs as "Sample / Synthetic"
- Do not claim real-world applicability

## 10. Review Checklist

Before publishing any report:
- [ ] No investment advice present
- [ ] No forbidden claims present
- [ ] All disclaimers included
- [ ] No API keys in output
- [ ] No modification of core logic
- [ ] Output directory is git-ignored
- [ ] Reproducibility information complete
- [ ] Limitations clearly stated
