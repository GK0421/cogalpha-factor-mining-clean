# Reviewer Objection Response (Pre-emptive)

This document pre-empts likely reviewer objections and prepares honest, substantive responses. It is a drafting tool for the response-to-reviewers stage.

---

## Objection 1: "This is just a tool paper, not a finance paper."

**Reviewer concern:** The paper describes software architecture and protocols but does not produce new financial insights or empirical evidence about asset pricing.

**Our response:**

> We respectfully disagree with the framing. The core contribution of this paper is **methodological**, not empirical in the traditional sense. Finance as a discipline has repeatedly suffered from the "researcher degrees of freedom" problem (Harvey, Liu & Zhu, 2016) and the "factor zoo" (Cochrane, 2011). Our contribution is to propose a **replicable, auditable protocol** for LLM-driven factor discovery that explicitly addresses data snooping and information leakage — problems that are central to financial economics. The tool is the method; the method is the contribution. We explicitly acknowledge that empirical validation on real A-share data is ongoing and is reported as pending in Section X.

**Honest addendum:** If the reviewer insists, we will accept the paper is better suited for a methodology or computer science venue, and we have identified **Quantitative Finance** and **Finance Research Letters** as alternative targets.

---

## Objection 2: "Where is the real data?"

**Reviewer concern:** The paper lacks empirical results on real market data. All figures are labeled "illustrative protocol figure; not real-market evidence."

**Our response:**

> The reviewer is correct. This version of the paper is a **protocol draft** that presents the architecture, identification strategy, and audit tools. We do not claim to have real results. Real A-share data download, real DeepSeek execution, and real holdout audit are all **explicitly listed as pending** in the Missing Evidence Checklist (Appendix X) and the Real Execution Plan (Appendix Y). We believe transparency about current limitations is more scientifically valuable than synthetic results presented as real evidence. The next revision will replace all placeholders with real results after the execution plan is completed.

**Honest addendum:** We will not submit this version to a journal. It is a working paper / protocol draft only.

---

## Objection 3: "Why China A-share?"

**Reviewer concern:** The paper focuses on the China A-share market. Why not US data, which is more standard and has better data quality?

**Our response:**

> The China A-share market has unique institutional features that make it a particularly interesting and challenging testbed for factor discovery:
> 1. **Retail investor dominance:** The A-share market has a much higher retail participation rate than the US, which may produce different anomaly patterns (Liu et al., 2019).
> 2. **Price limits:** The 10% (20% for STAR board) daily up/down limits create mechanical return truncation that standard factor models do not handle well.
> 3. **ST delisting rules:** Special Treatment (ST) stocks have different trading rules and risk profiles, requiring explicit handling.
> 4. **T+1 trading:** The inability to sell on the same day as purchase affects intraday momentum and reversal strategies.
> 5. **Literature gap:** Systematic LLM-driven factor discovery on A-shares is scarce, while US market factor research is already extensive (Fama-French, Carhart, Q-factors, etc.).
>
> We agree that US validation would be a valuable extension and we plan to include it in future work.

**Honest addendum:** The A-share data is not yet downloaded; this is a planned contribution, not a completed one.

---

## Objection 4: "LLM randomness makes the results non-reproducible."

**Reviewer concern:** LLMs are stochastic. If you re-run the same prompt, you get different factors. How can the paper claim reproducibility?

**Our response:**

> We address LLM stochasticity through four mechanisms:
> 1. **Seed control:** All LLM calls use a fixed random seed (where the API supports it) and temperature is set to 0 for deterministic generation.
> 2. **Factor cards:** Every generated factor is stored in a factor card with the exact prompt, model version, parameters, and generated code. This allows exact reconstruction.
> 3. **Lineage tables:** The complete evolutionary genealogy is recorded, including parent factors, mutation operations, and crossover partners. This makes the selection process reproducible.
> 4. **ContaminationGuard:** The audit trail includes a complete log of every evaluation, every decision, and every rejection. This is stronger reproducibility than most empirical finance papers provide.
> 5. **Acknowledgment:** We acknowledge that exact bitwise reproduction may not be possible across API versions. We mitigate this by reporting results across multiple seeds and documenting the API version used.

**Honest addendum:** We have not yet run the real LLM pipeline, so this is a claimed protocol, not a validated result.

---

## Objection 5: "No-feedback to evolution is just a claim, not a proof."

**Reviewer concern:** The paper claims that holdout metrics never feed back into evolution, but how can the reader verify this?

**Our response:**

> The no-feedback property is enforced through **code-level verification**, not just policy statements:
> 1. **Architecture separation:** The holdout audit runs in a separate stage after the factor library is frozen. There is no code path from the holdout evaluator back to the evolution module.
> 2. **ContaminationGuard:** A static analyzer scans all factor code and the evolution pipeline for forbidden variable references (`forward_return`, `test_metrics`, `holdout_metrics`). If any such reference is found, the pipeline halts and logs the violation.
> 3. **Filesystem isolation:** Holdout results are written to a separate output directory with read-only permissions from the evolution process.
> 4. **Audit trail:** The complete execution log is available for independent inspection. Any reviewer can verify that no holdout metric appears in the evolution log.
>
> We agree that a formal proof of information non-flow would be stronger, and we are exploring static analysis tools that can provide formal guarantees.

**Honest addendum:** The ContaminationGuard is implemented and unit-tested, but it has not yet been run on a real full pipeline execution.

---

## Summary

| # | Objection | Response Strategy | Honest Status |
|---|-----------|-------------------|---------------|
| 1 | "Just a tool paper" | Reframe as methodological contribution | Valid objection; we acknowledge this is a method contribution |
| 2 | "Where is real data?" | Transparently state it's a protocol draft | Valid; we do not claim otherwise |
| 3 | "Why A-share?" | Institutional features + literature gap | Valid motivation; data pending |
| 4 | "LLM non-reproducible" | Seed + cards + lineage + audit trail | Protocol designed; not yet validated |
| 5 | "No-feedback not proven" | Code-level verification + ContaminationGuard | Implemented; not yet run on real pipeline |

---

*Status: This is a drafting document. Responses will be refined after real reviewer comments are received.*
