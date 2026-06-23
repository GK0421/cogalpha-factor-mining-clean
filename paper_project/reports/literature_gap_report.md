# Literature Gap Analysis

## Overview

This document identifies the gaps in the existing literature that the CogAlpha factor-mining framework is designed to address.

---

## 1. Researcher Degrees of Freedom in Traditional Factor Research

**Gap:** Asset pricing researchers face extensive "researcher degrees of freedom" — the freedom to choose sample periods, variable definitions, functional forms, and test specifications. This flexibility, combined with the incentive to publish significant results, leads to widespread data snooping and specification search (Harvey, Liu & Zhu, 2016; Ioannidis, 2005). Traditional factor research rarely provides an auditable trail of how hypotheses were generated, modified, and selected.

**How we fill it:** CogAlpha replaces ad-hoc human exploration with a structured, LLM-driven hypothesis generation pipeline where every candidate factor is logged in a lineage table with a complete genealogy.

---

## 2. LLM Hypothesis Generation Amplifies Data-Snooping Risk

**Gap:** Large language models can generate thousands of candidate hypotheses in minutes. While this expands the search space, it also dramatically increases the risk of false discovery through massive multiple testing (Lopez de Prado, 2018). Most existing LLM-for-finance applications treat the LLM as a black-box oracle without addressing the statistical implications of scaled hypothesis generation.

**How we fill it:** We explicitly model the LLM as a hypothesis generator (not a validator) and couple it with a strict train-only evaluation protocol to prevent circular reasoning.

---

## 3. Lack of Auditable LLM Factor Discovery Pipelines

**Gap:** To our knowledge, no existing framework provides a fully auditable, end-to-end pipeline for LLM-driven factor discovery that includes:
- Complete factor cards with code, inputs, and outputs
- Lineage tables tracking parent-child relationships
- Contamination guards preventing information leakage
- Immutable audit trails

**How we fill it:** CogAlpha introduces factor cards, lineage tables, and a ContaminationGuard as first-class architectural components, making the entire discovery process reproducible and auditable.

---

## 4. Absence of Train-Only + No-Feedback Holdout Separation

**Gap:** Existing genetic programming and machine learning approaches to factor discovery typically use a single dataset for both training and selection, or employ weak forms of cross-validation that do not prevent information leakage from holdout metrics back into the evolutionary loop (Arnott et al., 2016). A true "Chinese wall" between training and holdout evaluation is rarely implemented in open-source factor mining tools.

**How we fill it:** We enforce a strict protocol: (a) selection operates only on training-period metrics; (b) the factor library is frozen before holdout evaluation; (c) holdout metrics are physically prevented from feeding back into evolution, ranking, or parent selection.

---

## 5. Systematic Validation on China A-Share Market Is Missing

**Gap:** While factor research on US markets is extensive (Fama-French, Carhart, Q-factors), systematic LLM-driven factor discovery and validation on the China A-share market remains scarce. A-share markets have unique institutional features — retail investor dominance, price limits (up/down), ST delisting rules, and T+1 trading — that require tailored validation frameworks (Liu et al., 2019).

**How we fill it:** We design the entire pipeline with A-share market structures in mind and plan to validate on full-market A-share data (5000+ stocks).

---

## 6. Conclusion

The CogAlpha framework addresses five interrelated gaps:
1. Uncontrolled researcher degrees of freedom
2. LLM-scaled data-snooping risk
3. Non-auditable discovery pipelines
4. Absence of rigorous train/holdout separation
5. Lack of systematic A-share validation

By combining structured LLM hypothesis generation with train-only evolution, frozen holdout audit, and full process transparency, this work makes a methodological contribution that goes beyond any specific factor discovered.

---

*Status: Literature review is pending. The above references are standard citations in the field; full retrieval and verification of each source is required before submission.*
