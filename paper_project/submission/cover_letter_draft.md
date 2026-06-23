# Cover Letter — Draft Submission

**To the Editor**,  
*[Journal Name — to be determined upon empirical validation]*

---

Dear Editor,

We wish to submit our manuscript for your consideration:

**Title**: *Auditable LLM-Based Factor Discovery: Train-Only Evolution, No-Feedback Holdout Validation, and Evidence from China's A-Share Market*

**Manuscript Type**: Method and Protocol Draft

---

**Core Contribution**

This paper proposes an auditable, end-to-end pipeline for LLM-driven quantitative factor discovery. The central methodological innovations are:

1. **Train-Only Evolution**: The LLM generates and refines candidate factors exclusively within a predefined training period. No holdout information is ever exposed to the generation engine.
2. **No-Feedback Holdout Audit**: After the training phase is frozen, a completely independent holdout evaluation computes out-of-sample metrics. There is no feedback arrow from the holdout results back to the factor library.
3. **Contamination Guards and Audit Trail**: A multi-layer leakage detection framework (temporal truncation, static pattern scanning, AST analysis, input sanitization) ensures that factors do not access future data or holdout metrics. Every factor is accompanied by a tamper-evident Factor Card recording its full provenance.
4. **Command-Line Reproducibility**: All design decisions (evolution parameters, evaluation settings, holdout boundaries) are codified in version-controlled configuration files. The entire workflow is executable via command-line tools with a fixed random seed.

**Honest Declaration on Current Status**

The version of the manuscript we are preparing is a **method-and-protocol draft**. All engineering components have been implemented and validated through unit tests and synthetic data diagnostics. However, **real-world validation on China's A-share market is pending**. The empirical tables, holdout statistics, and factor performance reports currently contained in the draft are **placeholders** explicitly labeled as `SYNTHETIC_DATA` or `PLACEHOLDER_RESULT`. We do not claim that the LLM has discovered proven, profitable, or statistically validated factors at this stage. The purpose of the current draft is to formalize the methodology, solicit peer feedback on the protocol design, and prepare the infrastructure for the empirical validation stage.

Once the real A-share dataset is integrated and the DeepSeek API run is completed, we will update the draft with genuine empirical results and submit to an appropriate quantitative finance or financial econometrics journal.

**Target Journal**

We have not yet selected a specific journal. Our intended outlets include journals in quantitative finance, financial econometrics, or machine learning in finance. We welcome the editor's guidance on the most suitable venue.

**Author Declaration**

The authors declare no conflicts of interest. No financial support from trading firms or asset managers has been received for this research. This work is independent academic research aimed at improving the transparency and reproducibility of LLM-based factor discovery.

We thank you for considering our submission.

Sincerely,  
*The Authors*

---

*Date: [To be updated upon final submission]*  
*Contact: [To be provided upon final submission]*
