# Research Claim Boundaries

## What We Are Allowed to Claim

The CogAlpha framework is a research methodology for documenting factor mining using LLMs and evolutionary algorithms. We are allowed to make the following claims:

1. **Methodological claims**: We describe a reproducible pipeline for factor generation, evaluation, and holdout auditing.
2. **Descriptive statistics**: We report in-sample and out-of-sample metrics as descriptive statistics, not as proof of predictive ability.
3. **Transparency claims**: We disclose data sources, preprocessing steps, limitations, and known issues.
4. **Reproducibility claims**: We provide the code, configuration, and instructions necessary for independent replication.
5. **Documentation claims**: We document the LLM abstraction layer, data quality, and experimental lineage.

## What We Are NOT Allowed to Claim

The following claims are **strictly forbidden** in all reports, documentation, and communications:

| Forbidden Claim | Reason |
|-----------------|--------|
| "Stable alpha" | Alpha is not stable; market conditions change. |
| "Buy recommendation" | Not licensed to provide investment advice. |
| "Sell recommendation" | Not licensed to provide investment advice. |
| "Investment advice" | Framework is research-only. |
| "Guaranteed return" | No financial return is guaranteed. |
| "Risk-free" | All strategies carry risk. |
| "Outperformance guarantee" | Past performance does not guarantee future results. |
| "Market timing ability" | No evidence of systematic market timing. |
| "Proven predictive power" | Holdout metrics are diagnostic, not proof. |
| "Production-ready" | Framework is research prototype, not production system. |

## Enforcement

- `PaperReportConfig.forbidden_claims` lists all forbidden claims.
- `LimitationStatement` explicitly documents what is NOT claimed.
- Security scans grep for forbidden phrases in `src/`, `docs/`, and `tests/`.
- Tests verify that no forbidden claims appear in generated markdown.

## Consequences of Violation

Including forbidden claims in reports:
- Undermines research integrity
- May mislead readers into financial decisions
- Violates the framework's research-only mission
- May have legal and ethical implications

## Correct Language

Instead of: | Use:
---|---
"This factor generates stable alpha." | "This factor has a positive in-sample IC."
"Buy the top quantile." | "The top quantile had higher historical returns."
"Our strategy outperforms." | "Our pipeline documented the following metrics."
"Risk-free returns." | "Returns are not risk-adjusted in this report."
"Proven predictive ability." | "Holdout metrics are diagnostic only."

## Disclaimer

This document is part of the research integrity framework. It does not constitute legal advice. Consult qualified legal counsel for questions about regulatory compliance.
