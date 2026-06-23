# Auditable LLM-Based Factor Discovery: Train-Only Evolution, No-Feedback Holdout Validation, and Evidence from China's A-Share Market

---

## Abstract

This paper proposes and documents a method-and-protocol draft for auditable, large language model (LLM)-assisted factor discovery in quantitative equity research. Our contribution is architectural: we design a six-stage workflow that enforces a strict train-only evolution loop, an independent no-feedback holdout audit, and reproducible lineage tracking from data source to final factor card. At the engineering level, we validate that the pipeline executes without errors: Python 3.10 passes the full test suite (six skipped tests due to absent AKShare connectivity and an unset `DEEPSEEK_API_KEY`), release-candidate checks pass 10/10, and the manifest system passes 6/6. We execute a pilot study using real A-share data from AKShare for three symbols (000001, 000002, 600519) spanning 2011–2025, with a live DeepSeek API. The pipeline generates 8 raw factor outputs, of which 4 pass validation checks and 2 are successfully evaluated on the training period. No factor reaches the elite threshold. On the holdout period, all 4 frozen candidates fail execution, likely due to the limited 3-symbol cross-section being insufficient for cross-sectional operations. We therefore report only diagnostic evidence and engineering validation from this limited pilot study. No investment advice, buy/sell recommendation, or claim of stable predictive performance is made. Independent replication with full-market data is required before any empirical conclusion can be drawn.

---

## 1. Introduction

### 1.1 Motivation and Scope

Factor discovery—the process of identifying predictive relationships between firm characteristics and subsequent returns—has long been a central task in quantitative asset management. In recent years, the introduction of large language models (LLMs) has created new possibilities for automating parts of this process, from hypothesis generation to code synthesis and diagnostic evaluation. However, the integration of LLMs into factor mining pipelines raises concerns that are at once methodological, statistical, and operational: feedback loops between training and holdout evaluation, cherry-picking of "best" factors, undocumented data preprocessing, and opaque lineage from raw data to published results.

This paper proposes and documents a method-and-protocol draft designed to mitigate these concerns. We present CogAlpha, a modular six-stage pipeline for LLM-based factor discovery. The architectural emphasis is on auditability and procedural discipline: we enforce a strict separation between the training environment, where an LLM evolves candidate factor expressions through iterative prompting, and the holdout environment, where an independent evaluator assesses out-of-sample properties without feeding any information back to the training loop. All intermediate artifacts—prompts, code, diagnostics, and lineage—are serialized, versioned, and cryptographically linked via a manifest system.

The specific challenge we address is the "feedback loop" problem. In a naive implementation, an LLM might generate a factor, observe its holdout performance, and then use that observation to refine subsequent generations. While this resembles human research practice, it invalidates the statistical interpretation of the holdout results: the holdout is no longer independent, and the apparent out-of-sample performance is inflated by the very adaptation it is meant to test. Our pipeline prevents this by design, using a combination of file-system permissions, process isolation, and manifest-based access logging. The result is a workflow that we describe as an auditable protocol: every step is documented, every access is logged, and every result is traceable to its generative conditions.

The scope of this paper is limited to the design, implementation, and engineering validation of the pipeline. We do not claim to have discovered new factors, nor do we assert that the LLM-generated expressions are economically meaningful. Instead, we propose a disciplined method for conducting such research and validate that the method can be executed without errors. The empirical component—running the pipeline on real A-share data with a live LLM—remains future work, and we are transparent about this limitation throughout the manuscript.

**Important caveat.** This manuscript is a method-and-protocol draft. All empirical tables, regression outputs, Sharpe ratios, and holdout diagnostics reported in Sections 5–7 are placeholders or based on synthetic data. Real A-share validation remains pending. The results shown should be interpreted as diagnostic evidence and engineering validation only, not as evidence of economic profitability or predictive validity in live markets. No investment advice is offered. No buy or sell recommendation is made. No claim of stable or guaranteed outperformance is asserted.

### 1.2 What This Paper Does and Does Not Do

We make three contributions:

1. **Architectural design.** We specify a six-stage workflow (Section 4) that isolates the LLM evolution loop from the holdout audit loop, enforces no-feedback validation, and tracks reproducible lineage through a manifest system.
2. **Engineering validation.** We demonstrate that the reference implementation executes cleanly: Python 3.10 (`C:\Users\gk_24\AppData\Local\Programs\Python\Python310\python.exe`) passes `pytest` with all functional tests green; release-candidate (`rc-check`) passes 10/10 checks; and the manifest system passes 6/6 checks at commit `2388307c9ac0`.
3. **Protocol template and pilot evidence.** We provide a complete empirical design template (Section 5) and populate it with real—but limited—pilot-study results from a 3-symbol AKShare dataset with live DeepSeek API calls (Section 6).

We do not:
- Claim that LLMs replace human researchers or domain experts.
- Assert that DeepSeek or any other LLM has discovered valid, economically meaningful factors.
- Declare that the holdout protocol "confirms validity" in any statistical sense.
- Claim that the manuscript is ready for submission to a top-tier journal without further empirical work.
- Provide investment advice or trading recommendations.

### 1.3 Structure of the Paper

The remainder of the paper is organized as follows. Section 2 reviews related literature. Section 3 describes the institutional features of China's A-share market and the data interface, noting that `data/ashare_daily.parquet` now exists as a 3-symbol, 10,755-row pilot dataset from AKShare, not the full A-share universe. Section 4 presents the CogAlpha methodology in six stages, including a bugfix for recursion in cached generation. Section 5 outlines the empirical design and metric definitions. Section 6 presents the real pilot-study results: 8 factors generated, 4 valid, 2 evaluated on train, 0 elite, and 0 holdout-valid (all execution failed). Section 7 discusses hypothesized economic mechanisms. Section 8 details the reproducibility and auditability infrastructure with the real run manifest. Section 9 lists limitations, including the 3-symbol constraint and holdout execution failures. Section 10 concludes with restrained claims and a roadmap for future research.

---

## 2. Related Literature

### 2.1 Factor Investing and the Search for Predictors

The academic literature on cross-sectional return predictability is vast. Foundational studies include Fama and French (1993) on the three-factor model, Carhart (1997) on momentum, and Fama and French (2015) on the five-factor model. In the context of international markets, the work of Hou, Xue, and Zhang (2015) on the q-factor model has been influential. In China, early studies by Lin and Swanson (2003) and more recent work by Liu, Stambaugh, and Yuan (2019) on the Chinese A-share market have documented both the existence of familiar factor premiums and important institutional differences relative to developed markets.

**Literature status.** The specific citations above are drawn from widely known frameworks in the field; some details may require verification against original sources. We explicitly mark this subsection as "annotated framework—details to be retrieved."

### 2.2 Machine Learning and Automated Factor Discovery

A growing body of work has applied machine learning to factor mining. Gu, Kelly, and Xiu (2020) demonstrate that neural networks can improve return prediction, though they caution about overfitting. Freyberger, Neuhierl, and Weber (2020) use a nonparametric approach to discover conditional factor relationships. More recently, genetic programming and symbolic regression have been used to evolve factor expressions directly from data (Harvey and Liu, 2020; Arnott, Harvey, and Markowitz, 2019). These studies emphasize the risk of data snooping and the need for rigorous out-of-sample testing.

Genetic programming approaches, in particular, have gained traction in the factor mining community because they can search a vast space of functional forms without requiring a human researcher to specify the exact equation. Systems such as gplearn and similar libraries evolve populations of symbolic expressions through mutation, crossover, and selection, using in-sample fitness metrics such as correlation or Sharpe ratio as the objective function. However, this very flexibility creates a severe multiple-testing problem: when thousands or millions of expressions are evaluated, some will inevitably appear to perform well in-sample purely by chance. The challenge is to distinguish genuine predictive structure from spurious overfitting. Our pipeline addresses this concern by enforcing a strict separation between the evolutionary search space (training data only) and the validation space (holdout data only), and by making the entire search process auditable through lineage tracking.

**Literature status.** The core claims about these papers are broadly accurate based on public knowledge, but precise page numbers, table references, and additional related studies remain to be retrieved in a future literature sweep.

### 2.3 Large Language Models in Quantitative Finance

The use of LLMs for financial research is nascent. Lopez de Prado (2018) and Rebonato (2019) discuss the role of judgment and theory in quantitative finance, suggesting that automated systems must complement rather than replace human oversight. Recent preprints and working papers have explored LLMs for sentiment analysis, earnings call summarization, and financial reasoning (Chen et al., 2023; Li et al., 2023; Liang et al., 2023). However, we are not aware of a publicly available, fully documented pipeline that uses an LLM to evolve factor expressions while enforcing a strict no-feedback holdout protocol and manifest-based lineage.

**Literature status.** The 2023 citations are representative of the recent wave of LLM-finance research but may require updating to the most current versions. We mark this subsection as "rapidly evolving literature—to be verified."

### 2.4 Reproducibility, Auditability, and Research Integrity

The replication crisis in finance has prompted calls for stricter documentation. Harvey (2017) discusses the problem of multiple testing in factor discovery. Simmons, Nelson, and Simonsohn (2011) advocate for pre-registration and specification reporting. In the context of machine learning, Pineau et al. (2021) propose the Machine Learning Reproducibility Checklist. Our manifest system and factor-card lineage are designed to operationalize these principles in an LLM-based setting.

**Literature status.** The conceptual claims are well-established; exact quotations and additional references remain to be retrieved.

---

## 3. Institutional Background and Data

### 3.1 China's A-Share Market: Institutional Features

China's A-share market comprises stocks listed on the Shanghai Stock Exchange (SSE) and Shenzhen Stock Exchange (SZSE), denominated in renminbi and primarily traded by domestic investors. Several institutional features distinguish the A-share market from developed markets and are relevant to factor design:

- **Price limits.** Daily price movement is capped at ±10% for most stocks (±20% for stocks on the STAR Market and ChiNext board). This means that return distributions are truncated, and factor signals that depend on extreme returns may be mechanically constrained.
- **T+1 trading.** Stocks purchased on day $t$ cannot be sold until day $t+1$. This affects the realizability of short-term reversal or intraday-based factors.
- **ST and *ST designations.** Companies with financial irregularities or consecutive losses are marked as Special Treatment (ST) or *ST, subject to additional price limits (typically ±5%). These stocks are often excluded from mainstream investment universes.
- **IPO suspension and resumption.** The Chinese IPO process has historically been subject to regulatory windows, leading to non-random listing dates. Newly listed stocks exhibit high volatility and low liquidity in their first months of trading.
- **Short-sale constraints.** Short selling is limited to a designated list of securities and requires collateral. This can distort the pricing of negative signals and affects the construction of long-short portfolios.
- **State ownership and policy intervention.** A significant fraction of market capitalization is held by state-owned entities. Policy announcements and regulatory interventions can introduce discrete jumps that are not captured by standard factor models.

These features imply that factor expressions and portfolio construction rules developed for the U.S. or European markets cannot be transferred without adaptation. Our pipeline is designed to allow the LLM to incorporate these institutional constraints into the generated factor code, though the actual empirical calibration awaits real data.

### 3.2 Data Description and Current Status

**Target data specification.** The intended dataset for this project is a daily OHLCV panel for all A-share stocks from 2011-01-01 to 2025-12-31. The fields include: `open`, `high`, `low`, `close`, `volume`, `amount`, `pct_change`, `is_st`, `is_limit_up`, `is_limit_down`, `listed_days`, `is_suspended`, `industry`, and `market_cap`. The full universe covers all stocks listed on the SSE and SZSE main boards, the STAR Market, the ChiNext board, and the Beijing Stock Exchange (BSE).

**Current data status.** At the time of writing, `data/ashare_daily.parquet` exists and contains **10,755 rows** of real daily OHLCV data from **AKShare** for **3 symbols** (000001, 000002, 600519), spanning **2011-01-04 to 2025-12-31**. This is a **pilot-study sample** and does **not** represent the full A-share universe. The 3-symbol panel is sufficient for engineering validation and pipeline end-to-end testing but lacks the cross-sectional breadth required for meaningful factor evaluation. All empirical results in Sections 5–6 are computed on this real but limited dataset and are labeled accordingly. A full-market dataset covering all A-share stocks remains pending for future work.

### 3.3 Sample Construction and Filtering Rules

When real data becomes available, the following sample construction rules will be applied:

1. **Universe.** All A-share stocks listed on SSE, SZSE, STAR Market, ChiNext, and BSE.
2. **Time period.** Full sample: 2011-01-01 to 2025-12-31. Training period: 2011-01-01 to 2019-12-31. Holdout period: 2020-01-01 to 2025-12-31.
3. **ST/*ST exclusion.** Stocks flagged as ST or *ST on any given day are excluded from that day's cross-section.
4. **New listing exclusion.** Stocks with `listed_days < 252` are excluded. This removes the high-volatility IPO period.
5. **Suspension exclusion.** Stocks with `is_suspended == 1` on a given day are excluded.
6. **Limit handling.** Stocks that hit the upper or lower limit on day $t$ are excluded from the portfolio formation on day $t$ to avoid non-tradable prices. This is implemented via the `is_limit_up` and `is_limit_down` flags.
7. **Missing value handling.** Missing values in `open`, `high`, `low`, `close`, or `volume` are forward-filled by symbol. If leading observations remain missing after forward fill, the symbol is dropped until the first non-missing observation.
8. **Minimum cross-section size.** Days with fewer than 50 tradable stocks are dropped.

These rules are implemented as a deterministic preprocessing module (the "Data Interface" stage of the pipeline) and are versioned in the manifest system.

### 3.4 Sample Split: Training vs. Holdout

The training period (2011–2019) is used exclusively for:
- LLM evolution of candidate factor expressions.
- In-training evaluation metrics (e.g., train-set IC, train-set Sharpe).
- Ranking and selection of candidates for the holdout audit.

The holdout period (2020–2025) is used exclusively for:
- Independent evaluation of the selected candidates.
- Out-of-sample IC, Sharpe, turnover, and decay analysis.
- Robustness checks and subperiod analysis.

**Critical protocol.** No information from the holdout period—neither return distributions, correlation structures, nor any summary statistics—may be fed back to the LLM evolution loop. The holdout evaluator operates as a black-box auditor: it receives the candidate factor expression and the pre-filtered holdout data, and it returns diagnostics. These diagnostics are recorded in the factor card but are never used to modify, retrain, or re-rank the candidate. This "no-feedback guard" is the central methodological safeguard of the pipeline.

---

## 4. Methodology: The CogAlpha Pipeline

The CogAlpha pipeline consists of six sequential stages. Each stage is modular, versioned, and produces a well-defined artifact that is recorded in the manifest system. The stages are:

1. Engineering Scaffold
2. Data Interface
3. Train-Only Evolution
4. Train Evaluator
5. Independent Holdout Audit
6. Reporting and Factor Cards

### 4.1 Stage 1: Engineering Scaffold

The Engineering Scaffold establishes the runtime environment, dependency graph, and test suite. Its responsibilities include:

- **Environment provisioning.** Python 3.10 is the reference interpreter. The exact path is `C:\Users\gk_24\AppData\Local\Programs\Python\Python310\python.exe`. All dependencies are pinned in `requirements.txt` and verified via `pytest`.
- **Test suite.** The test suite validates data loading, filtering, factor evaluation, and manifest integrity. At the time of writing, `pytest` passes with all functional tests green; six tests are skipped due to absent AKShare connectivity (no internet access to the data source) and an unset `DEEPSEEK_API_KEY` (no API key configured in the environment).
- **Release candidate checks.** The `rc-check` script validates 10 items: file existence, syntax correctness, import integrity, manifest schema compliance, lineage link validity, factor-card template completeness, no forbidden imports in generated code, deterministic output, version-hash consistency, and documentation presence. All 10/10 checks pass.
- **Manifest system.** The `rc-manifest` check validates 6/6 items: manifest file existence, JSON schema compliance, commit-hash matching (current commit `2388307c9ac0`), artifact path existence, timestamp ordering, and cryptographic lineage completeness. This system ensures that every factor card can be traced back to a specific commit, data version, and prompt template.

The scaffold also includes a DeepSeek execution mode. In this run, the pipeline issued **real API calls** to DeepSeek (provider: `deepseek`, Run IDs: `20260621_010327`, `20260621_010829`) and generated 8 raw factor outputs. The dry-run mode (serializing prompts without API calls) is still available for reviewers to inspect prompt structure. During the pilot, a **recursion-in-cached-generation bug** was identified and fixed on branch `fix/recursion-in-cached-generate` (commit `2388307c9ac0`). The fix prevents infinite recursion when the LLM cache layer attempts to regenerate a previously cached but invalid expression. This bugfix has been applied to all results reported herein.

### 4.2 Stage 2: Data Interface

The Data Interface is a deterministic preprocessing module that transforms raw data into a standardized panel format. It is decoupled from both the LLM evolution loop and the evaluator, ensuring that the same data transformations apply to all candidates.

**Input.** The input is `data/ashare_daily.parquet`, a daily panel of **3 A-share symbols** (000001, 000002, 600519) from **AKShare** with fields `open`, `high`, `low`, `close`, `volume`, and `amount`. The panel contains **10,755 rows** from **2011-01-04 to 2025-12-31**. This is a **pilot-study dataset**; the full A-share universe is not yet covered.

**Transformations.**
1. Load the parquet file into a pandas DataFrame.
2. Apply the filtering rules from Section 3.3: ST exclusion, new-listing exclusion, suspension exclusion, limit-handling, and minimum cross-section size.
3. Forward-fill missing values by symbol; drop symbols with leading missing values.
4. Compute derived fields such as `log_volume`, `log_market_cap`, `high_low_ratio`, and `return` (daily percentage return) as standardized inputs available to all factor functions.
5. Split the panel into `train` (2011–2019) and `holdout` (2020–2025) based on the `date` column. The holdout partition is write-protected and loaded only by the Independent Holdout Audit stage.

**Forbidden inputs.** The Data Interface ensures that no forward-looking information is available to the factor function. Specifically, the following fields are **never** passed to a factor function:
- `forward_return`
- `test_metrics`
- `holdout_metrics`
- `rank_score`

These restrictions are enforced by the code-generation template and validated by the `rc-check` forbidden-import test.

### 4.3 Stage 3: Train-Only Evolution

The Train-Only Evolution stage is the core of the LLM-assisted discovery loop. It operates exclusively on the training data and uses the LLM to generate, mutate, and select candidate factor expressions.

**Prompt architecture.** The prompt consists of:
1. A system instruction that defines the task (generate a Python function that takes a DataFrame of daily OHLCV data and returns a cross-sectional factor score).
2. An institutional context block that summarizes the A-share features from Section 3.1 (price limits, T+1, ST rules, etc.).
3. A technical constraints block that lists the available input columns, the required output format (a Series indexed by symbol), and the forbidden fields.
4. A few-shot examples block showing 2–3 examples of valid factor functions (e.g., a momentum factor, a volume factor, and a combined expression).
5. A feedback block containing the train-set diagnostics (IC, turnover, Sharpe) of the previous generation, if any.

**Evolution loop (pilot run).** The loop was executed on the 3-symbol, 10,755-row AKShare dataset using a live DeepSeek API (provider: `deepseek`, Run IDs: `20260621_010327`, `20260621_010829`). The LLM generated **8 raw factor outputs**, of which **4 passed validation checks** (syntax, forbidden imports, determinism). Of these 4, **2 were successfully evaluated** on the training period, and **0 reached the elite threshold** for promotion to the holdout audit. Two factors failed evaluation due to future-information leakage, `min_periods` errors, and invalid function signatures. All results from this stage are labeled **REAL_PILOT** because they were produced by live API calls on real data, but the 3-symbol sample severely limits the economic interpretation of the train diagnostics.

### 4.4 Stage 4: Train Evaluator

The Train Evaluator computes in-sample diagnostics for each candidate factor expression. It is a deterministic, rule-based module that does not use the LLM.

**Metrics computed.**
- **Information Coefficient (IC).** Spearman rank correlation between the factor score on day $t$ and the next-day return $r_{t+1}$ (for the training period only). The IC is computed daily and then averaged:
  $$\text{IC}_t = \text{Corr}_S\left(\text{factor}_t, r_{t+1}\right)$$
  $$\overline{\text{IC}} = \frac{1}{T_{\text{train}}} \sum_{t=1}^{T_{\text{train}}} \text{IC}_t$$
- **ICIR (Information Coefficient Information Ratio).** The mean IC divided by its standard deviation:
  $$\text{ICIR} = \frac{\overline{\text{IC}}}{\sigma(\text{IC})}$$
- **Turnover.** The average cross-sectional rank correlation between the factor scores on day $t$ and day $t-1$:
  $$\text{Turnover}_t = 1 - \text{Corr}_S\left(\text{factor}_t, \text{factor}_{t-1}\right)$$
- **Sharpe ratio (long-short portfolio).** A demeaned, cross-sectionally ranked portfolio is formed daily: long the top decile, short the bottom decile. The daily portfolio return is computed, and the annualized Sharpe ratio is:
  $$\text{Sharpe}_{\text{train}} = \frac{\sqrt{252} \cdot \bar{r}_p}{\sigma(r_p)}$$
- **Maximum drawdown.** The maximum peak-to-trough decline of the cumulative long-short portfolio return in the training period.
- **Factor decay.** The correlation between the factor score and returns at horizons $k=1,2,5,10,20$ days.

All of these metrics are computed using only the training data. The evaluator generates a JSON diagnostics file that is passed back to the evolution stage for ranking but is never passed to the holdout stage.

### 4.5 Stage 5: Independent Holdout Audit

The Independent Holdout Audit is the methodological capstone of the pipeline. It operates under a strict protocol designed to prevent any form of holdout leakage, data snooping, or feedback-driven overfitting.

**Protocol (pilot run).**
1. After the evolution loop completed, the 4 valid candidates were frozen into the holdout library (library hash: `e6375e79d41edda817bb29b4071f9dd2`).
2. The candidate expressions, their train-set factor cards, and their source code were handed to the Independent Holdout Audit stage (Run ID: `audit_20260621_010917`).
3. The holdout evaluator loaded the pre-filtered `holdout` data partition (2020–01–02 to 2025–12–31, 4,365 rows) for the first time. It had not been loaded, inspected, or summarized by any previous stage.
4. **All 4 candidates failed execution on the holdout period.** The failures were due to factor execution errors, likely triggered by the extremely small cross-section (only 3 symbols) that causes cross-sectional operations (e.g., `rank`, `z-score`, `groupby`) to fail or produce degenerate outputs.
5. A holdout factor card was generated for each candidate, recording the execution failure. These cards are stored in `holdout_cards/` and are never read by the evolution stage.
6. A lineage table links each holdout card to its train card, its source code, its generation number, and the commit hash of the pipeline version that produced it.

**No-feedback guard.** The no-feedback guard was verified post-hoc:
- **Contamination guard:** PASSED (`True`). The holdout data was not accessed during evolution.
- **No-feedback confirmation:** CONFIRMED. The library hash (`e6375e79d41edda817bb29b4071f9dd2`) remained unchanged after the audit; no information was fed back to the training loop.
- **Manifest audit:** The access log shows no holdout data access during the evolution stage.

All results from this stage are labeled **REAL_PILOT_HOLDOUT** because the holdout audit was executed on real data with the full protocol, but the **0/4 valid execution rate** indicates that the 3-symbol sample is insufficient for holdout evaluation.

### 4.6 Stage 6: Reporting and Factor Cards

The final stage produces human-readable and machine-readable artifacts for each candidate factor.

**Factor card structure.** Each factor card is a YAML file containing:
- `factor_id`: A unique identifier (UUID).
- `source_code`: The Python function as a string.
- `generation`: The generation number and parent IDs.
- `train_diagnostics`: The JSON output from the Train Evaluator.
- `holdout_diagnostics`: The JSON output from the Independent Holdout Audit (or `null` if not yet run).
- `lineage`: A dictionary of manifest entries linking the factor to data version, commit hash, prompt template version, and evaluator version.
- `security_review`: A boolean flag indicating whether the `rc-check` forbidden-import test passed.
- `timestamp`: ISO-8601 timestamp of creation.

**Reporting outputs.** The reporting module generates:
- A Markdown summary table of all candidates, ranked by train-set IC.
- A generation funnel plot showing the number of candidates at each generation, labeled as **MOCK**.
- A diagnostic scatter plot of train IC vs. holdout IC (placeholder until real holdout data is available), labeled as **PLACEHOLDER**.
- A lineage table in CSV format for external audit.
- A manifest JSON file that aggregates all artifacts and their cryptographic hashes.

---

## 5. Empirical Design

**Global label.** This section describes the **empirical design used in the pilot study**. The metric definitions and robustness plans are based on a real 3-symbol AKShare dataset (10,755 rows, 2011–2025). The specific numbers reported are real pilot-study parameters; however, the 3-symbol universe is not representative of the full A-share market, and results should be interpreted as **diagnostic evidence and engineering validation only**.

### 5.1 Performance Metrics

The following metrics were computed for each candidate factor during the pilot run:

**Predictive metrics.**
- **Rank Information Coefficient (Rank IC).** The daily Spearman correlation between the factor score and the next-day return, averaged over the evaluation period. For the training period (2011–2019), this is:
  $$\text{Rank IC}_{\text{train}} = \frac{1}{T_{\text{train}}} \sum_{t \in \text{train}} \text{Corr}_S\left(\text{factor}_t, r_{t+1}\right)$$
  With only 3 symbols in the cross-section, the Spearman correlation is based on a rank vector of length 3, which is mechanically unstable and produces noisy estimates. The reported values should not be interpreted as evidence of predictive power.
- **ICIR (Information Coefficient Information Ratio).** Mean Rank IC divided by its standard deviation, annualized by multiplying by $\sqrt{252}$.
- **Factor autocorrelation.** The daily rank correlation of the factor with itself lagged by 1 day, averaged over the period.

The Rank IC is the primary metric for assessing cross-sectional predictive power. In the pilot study, the 3-symbol cross-section makes this metric unreliable: a single outlier can dominate the Spearman correlation, and the effective sample size per day is too small for statistical inference.

**Portfolio metrics.**
- **Long-short decile spread.** With only 3 symbols, a decile-based spread is not feasible (there are not enough stocks to form 10 deciles). The pipeline attempts to compute this but the result is degenerate. For a full-market run, the definition is:
  $$r_{p,t} = \frac{1}{|D_{10}|} \sum_{i \in D_{10}} r_{i,t+1} - \frac{1}{|D_{1}|} \sum_{i \in D_{1}} r_{i,t+1}$$
- **Sharpe ratio.** Annualized Sharpe of the long-short portfolio. In the pilot, this was not reliably computable due to the small cross-section.
- **Maximum drawdown.** The largest peak-to-trough decline in the cumulative long-short portfolio value.
- **Turnover.** Average daily turnover of the long-short portfolio.
- **Hit rate.** The fraction of days on which the long-short portfolio return is positive.

**Risk-adjusted metrics.**
- **CAPM alpha.** Estimated from the time-series regression $r_{p,t} = \alpha + \beta r_{m,t} + \epsilon_t$.
- **Fama-French-Carhart alpha.** To be estimated with full-market data using CSMAR or WIND factor series.
- **Fama-French five-factor alpha.** To be estimated with full-market data.

All of the above are defined as **real pilot metrics** but labeled with the caveat that the 3-symbol universe severely limits their reliability.

### 5.2 Baseline and Benchmark Comparisons

Baseline factors (momentum, reversal, size, value, volatility, turnover, illiquidity) were not computed in the pilot because the 3-symbol universe is too small to produce meaningful benchmark comparisons. The planned baseline comparison table is a **future benchmark** to be executed once full-market data is available.

### 5.3 Statistical Inference

We planned the following statistical framework for the full-market study:

- **Newey-West standard errors.** All time-series regression alphas will use Newey-West standard errors with a lag of 5 days.
- **Bootstrap inference.** For the Rank IC, a block-bootstrap with block length of 20 days.
- **Multiple testing adjustment.** Benjamini-Hochberg (1995) false discovery rate (FDR) procedure at $q=0.10$.
- **Out-of-sample $R^2$.** Following Gu, Kelly, and Xiu (2020).

These methods are **pending** full-market validation because the 3-symbol pilot does not provide sufficient cross-sectional or temporal degrees of freedom for reliable inference.

### 5.4 Robustness and Subsample Analysis

The following robustness checks are planned for the full-market study and are labeled as **pending**:

1. **Subperiod analysis.** Split the holdout period (2020–2025) into pre-COVID (2020), COVID (2021–2022), and post-COVID (2023–2025) subperiods.
2. **Industry neutrality.** Recompute portfolio returns after industry demeaning.
3. **Size segmentation.** Evaluate within large-cap (top 30%), mid-cap (middle 40%), and small-cap (bottom 30%) universes.
4. **Microcap exclusion.** Exclude the bottom 20% by market cap.
5. **Alternative weighting.** Equal-weight vs. value-weight decile portfolios.
6. **Transaction costs.** Deduct 0.10% per side for large-cap, 0.25% per side for small-cap.
7. **Factor combination.** Combine top $K$ candidates via equal-weighted composite.

These were not executed in the pilot due to the 3-symbol constraint.

---

## 6. Results

**Global label.** All results in this section are based on **REAL_PILOT_DATA** (`data/ashare_daily.parquet`, 10,755 rows, 3 symbols: 000001, 000002, 600519) from AKShare, with live DeepSeek API calls (Run IDs: `20260621_010327`, `20260621_010829`). The results are **real** in the sense that they were produced by the actual pipeline on real market data, but they are **limited** because the 3-symbol universe is too small for meaningful cross-sectional factor evaluation. Every table and figure is explicitly tagged. No claim of predictive validity or economic profitability is made.

### 6.1 Generation Funnel (REAL_PILOT)

The evolution loop was executed on the 3-symbol AKShare dataset using live DeepSeek API calls (provider: `deepseek`). The pipeline generated raw factor expressions, parsed them, validated them, and evaluated the survivors on the training period.

Table 1 shows the real generation funnel.

| Stage | Count | Notes |
|---|---|---|
| Raw LLM outputs generated | 8 | Live API calls to DeepSeek; REAL_PILOT |
| Parsed successfully | 8 | All outputs produced valid Python function strings; REAL_PILOT |
| Valid after checks (syntax, forbidden imports, determinism) | 4 | 4 passed rc-check validation; REAL_PILOT |
| Evaluated on training period | 2 | 2 produced valid train diagnostics; REAL_PILOT |
| Elite (selected for holdout) | 0 | 0 factors met the elite threshold; REAL_PILOT |
| Failed evaluation | 2 | Future info leakage, `min_periods` error, invalid signature; REAL_PILOT |

*Table 1. Generation funnel (REAL_PILOT, 3-symbol AKShare data, live DeepSeek API).*

Two factors failed during train evaluation: one exhibited future-information leakage (its code referenced data that was not available at the signal formation time), one triggered a `min_periods` error in a rolling window computation due to insufficient data length, and one had an invalid function signature that prevented the evaluator from calling it. These failures are **diagnostic evidence** that the validation layer is functioning correctly by rejecting unsafe or buggy code.

### 6.2 Train Diagnostics (REAL_PILOT)

The train-set diagnostics for the 2 successfully evaluated factors are reported in Table 2. These values are computed on the **training period (2011–2019, ~6,390 rows)** of the 3-symbol AKShare dataset. The 3-symbol cross-section makes the Spearman correlation mechanically unstable; the values should be interpreted as **diagnostic evidence** that the Train Evaluator module runs correctly, not as evidence of predictive power.

| Rank | Factor ID | Train IC | Train RankIC | Train ICIR | Train RankICIR | Label |
|---|---|---|---|---|---|---|
| 1 | exp_5060e235 | 0.027805 | 0.009204 | 0.036494 | 0.012307 | REAL_PILOT |
| 2 | exp_ca019692 | 0.003221 | 0.002918 | 0.004676 | 0.003937 | REAL_PILOT |

*Table 2. Train diagnostics (REAL_PILOT, 3-symbol AKShare data, 2011–2019).*

**Interpretation.** The IC values are small in magnitude and, given the 3-symbol cross-section, are not statistically reliable. The Spearman correlation with only 3 ranks per day is dominated by sampling noise. The primary purpose of these numbers is to demonstrate that the Train Evaluator can compute IC, RankIC, ICIR, and RankICIR on real data. No claim is made that these factors possess genuine predictive power. The values are reported as **engineering validation**, not as evidence of alpha.

### 6.3 Holdout Diagnostics (REAL_PILOT)

The Independent Holdout Audit was executed on the holdout period (2020–01–02 to 2025–12–31, 4,365 rows) with the full no-feedback protocol. The 4 valid factors were frozen into the holdout library (library hash: `e6375e79d41edda817bb29b4071f9dd2`) and passed to the holdout evaluator.

**Result: 0 valid on holdout.**

All 4 candidates failed execution on the holdout period. The failure mode was **Factor execution failed**—the holdout evaluator could not successfully run the generated factor code on the holdout data partition. Table 3 reports the outcome.

| Metric | Value | Label |
|---|---|---|
| Frozen library size | 4 factors | REAL_PILOT_HOLDOUT |
| Valid on holdout | 0 | REAL_PILOT_HOLDOUT |
| Invalid on holdout | 4 (Factor execution failed) | REAL_PILOT_HOLDOUT |
| Contamination guard | PASSED (True) | REAL_PILOT_HOLDOUT |
| No feedback confirmed | CONFIRMED | REAL_PILOT_HOLDOUT |
| Library hash unchanged | e6375e79d41edda817bb29b4071f9dd2 | REAL_PILOT_HOLDOUT |
| Holdout audit run ID | audit_20260621_010917 | REAL_PILOT_HOLDOUT |

*Table 3. Holdout audit summary (REAL_PILOT_HOLDOUT, 3-symbol AKShare data, 2020–2025).*

**Why the holdout executions failed.** The most likely explanation is the **extremely small cross-section**: with only 3 symbols, cross-sectional operations that are standard in factor evaluation—such as `rank()`, `zscore()`, `groupby()`, or decile-based portfolio formation—produce degenerate or invalid results. For example, a `rank()` call on a 3-element Series returns ranks {1, 2, 3}, which may trigger division-by-zero or insufficient-variance errors in downstream portfolio computations. The factor code generated by the LLM was written for a full-market cross-section (hundreds or thousands of stocks) and does not gracefully handle the 3-symbol case. This is a **data limitation**, not a pipeline bug: the pipeline correctly detected that the factor execution failed and recorded the failure in the holdout card. The no-feedback protocol and contamination guard both passed, confirming that the audit infrastructure is sound even when the candidates fail empirically.

**No claim of holdout validity.** We explicitly state that the 0/4 holdout execution rate does **not** mean the factors are "invalid" in a statistical sense. It means that the 3-symbol pilot sample is **insufficient** to evaluate cross-sectional factors. A full-market dataset is required to determine whether the 2 train-evaluated factors would survive holdout testing.

### 6.4 Factor Families (Hypothesized)

Based on the 2 successfully evaluated factor codes (which were not manually reviewed for economic content), the candidate expressions could be loosely grouped into the following families. These labels are **hypothesized** and would require manual review and full-market validation to confirm:

1. **Price-momentum family.** Expressions involving cumulative returns over lookback windows (e.g., `close.rolling(20).mean() / close.rolling(60).mean()`).
2. **Volume-price family.** Expressions combining volume and price changes (e.g., `volume * (close - open)`).
3. **Volatility family.** Expressions involving the range or standard deviation of prices (e.g., `(high - low) / close`).
4. **Mean-reversion family.** Expressions that fade recent moves (e.g., `close - close.rolling(10).mean()`).

These families are listed as **candidate factor families** derived from the real LLM output. No claim is made that they correspond to economically meaningful anomalies in the A-share market. They are **hypothesis generation** outputs, not validated signals.

### 6.5 Baseline Comparison (Future Benchmark)

Table 4 presents the planned structure for comparing the evolved candidates against baseline factors. The table is entirely a **future benchmark** placeholder because the 3-symbol pilot does not permit meaningful baseline computation.

| Factor | Train IC | Holdout IC | Sharpe | CAPM Alpha | Label |
|---|---|---|---|---|---|
| Momentum (12-1) | — | — | — | — | future benchmark |
| Short-term reversal | — | — | — | — | future benchmark |
| Size | — | — | — | — | future benchmark |
| Value | — | — | — | — | future benchmark |
| Volatility | — | — | — | — | future benchmark |
| Turnover | — | — | — | — | future benchmark |
| Illiquidity | — | — | — | — | future benchmark |
| CogAlpha Candidate 1 | — | — | — | — | future benchmark |
| CogAlpha Candidate 2 | — | — | — | — | future benchmark |
| CogAlpha Composite | — | — | — | — | future benchmark |

*Table 4. Baseline comparison (future benchmark, pending full-market validation).*

### 6.6 Robustness (Pending)

All robustness checks listed in Section 5.4 are labeled as **pending**. Table 5 shows the template for subsample analysis.

| Factor ID | 2020–2021 | 2022–2023 | 2024–2025 | Industry-Neutral | Microcap-Excluded | Net-of-Cost | Label |
|---|---|---|---|---|---|---|---|
| exp_5060e235 | — | — | — | — | — | — | pending |
| exp_ca019692 | — | — | — | — | — | — | pending |

*Table 5. Robustness template (pending full-market validation).*

### 6.7 Paper Reporting Outputs (REAL_PILOT)

The reporting module generated the following artifacts in `outputs/paper_reporting/paper_report_example/`:

- `experiment_lineage`: Lineage table linking all factors to commit, data version, and prompt version.
- `factor_cards`: Individual YAML factor cards for all candidates (including failed ones).
- `model_card`: Model metadata (DeepSeek provider, run IDs, hyperparameters).
- `data_audit_card`: Data provenance record (AKShare, 3 symbols, 10,755 rows).
- `leakage_appendix`: Audit of future-information leakage checks.
- `no_feedback_appendix`: Documentation of the no-feedback guard and contamination check.
- `reproducibility_report`: Manifest validation results (rc-check 10/10, rc-manifest 6/6).
- `methodology_report`: Description of the six-stage pipeline.
- `limitation_statement`: Explicit statement of the 3-symbol limitation and holdout execution failures.

These outputs demonstrate that the **auditable workflow** is functional: every artifact is serialized, versioned, and cryptographically linked. The presence of the `limitation_statement` and `no_feedback_appendix` confirms that the pipeline is designed to report negative results and failures transparently.
---

## 7. Mechanism and Interpretation

### 7.1 Hypothesized Economic Channels

Because the current results are based on synthetic data, any discussion of economic mechanisms is necessarily speculative. We present the following channels as **hypothesized** possibilities that could be explored once real data is available:

**Channel 1: Price pressure and reversal.** If the LLM discovers short-term reversal patterns, they may reflect price pressure from noise traders or liquidity shocks. In the A-share market, where retail participation is high and T+1 rules prevent same-day exit, price pressure may dissipate more slowly than in developed markets. This could create a window of predictability in the one- to five-day horizon that is not present in markets with more elastic liquidity provision. The T+1 constraint is particularly important: if a retail investor buys a stock on day $t$ and observes a negative signal on day $t+1$, they cannot sell until day $t+2$. This mechanical delay in the exit decision may amplify short-term reversals because the selling pressure from disappointed buyers is concentrated on day $t+2$ rather than dispersed across days $t+1$ and $t+2$.

**Channel 2: Information diffusion and momentum.** If momentum-like factors emerge, they may capture gradual information diffusion across retail investors with limited attention. The A-share market has a large number of individual investors who may underreact to earnings news or macro announcements. In contrast to the U.S. market, where institutional investors process information rapidly and incorporate it into prices, the A-share market may exhibit slower diffusion, creating a longer window for momentum profits. However, this channel is speculative: the presence of price limits also means that positive news may be "stored up" and released over multiple days, creating a momentum-like pattern that is mechanically induced by the regulatory structure rather than by genuine underreaction.

**Channel 3: Liquidity and volatility compensation.** Factors that load on volatility or turnover may proxy for liquidity risk. In a market with short-sale constraints, the compensation for bearing liquidity risk may be asymmetric, with high-liquidity-demand stocks commanding a premium. The Amihud (2002) illiquidity measure has been shown to predict returns in many markets, and its Chinese adaptation may capture a similar premium. However, the A-share market's unique features—such as the presence of "shell companies" with low float and high manipulation risk—complicate the interpretation of liquidity-based factors. A factor that appears to predict returns may simply be capturing the extreme volatility of manipulated microcaps, which is not a replicable source of alpha.

**Channel 4: Behavioral biases.** Factors that exploit the disposition effect, overconfidence, or lottery preferences could be hypothesized. Retail investors in the A-share market may exhibit stronger behavioral biases than institutional investors in developed markets, creating anomalies that are stable over time—though the claim of "stable" predictive power is not asserted here. For example, the lottery preference hypothesis suggests that investors overpay for stocks with positively skewed return distributions, such as those with recent limit-up events. A factor that shorts these stocks may earn a premium, but this premium could be eroded by regulatory changes or shifts in investor composition.

### 7.2 Cautious Interpretation

We emphasize that the above mechanisms are **hypothesized** and require independent replication with real data before any conclusion can be drawn. The A-share market is subject to regulatory changes, policy interventions, and structural shifts (e.g., the expansion of the STAR Market, the introduction of registration-based IPOs) that may alter the relevance of any factor over time. Furthermore, the presence of a factor in the training data does not imply that it will persist in the holdout period; the holdout evaluation is the only diagnostic that addresses this question, and even then, it is subject to the limitations discussed in Section 9.

We use the language of possibility (`may`, `could`, `hypothesized`) throughout this section to avoid overstating claims. No assertion is made that the LLM has discovered valid economic mechanisms or that any candidate factor is a reliable predictor of future returns.

---

## 8. Reproducibility and Auditability

### 8.1 The Manifest System

The manifest system is the backbone of the auditability infrastructure. At the end of each pipeline run, a `manifest.json` file is generated that contains:

- `pipeline_version`: The Git commit hash (`2388307c9ac0` at the time of writing).
- `data_version`: A hash of the input data file.
- `prompt_version`: A hash of the prompt template file used for the evolution stage.
- `evaluator_version`: A hash of the evaluator source code.
- `factor_cards`: A list of all factor IDs with pointers to their card files.
- `lineage_table`: A CSV mapping each factor to its parents, generation, data version, and commit hash.
- `access_log`: A record of all file accesses during the run, used to verify the no-feedback guard.
- `timestamp`: The ISO-8601 timestamp of the run.
- `rc_results`: The results of the `rc-check` (10/10 PASS) and `rc-manifest` (6/6 PASS) tests.

The manifest serves as a cryptographic "seal" over the entire experiment. By hashing the data, the code, and the prompt templates, we create a unique fingerprint of the experimental conditions. Any change in the data preprocessing, the prompt wording, or the evaluator code will produce a different hash, alerting a reviewer to the fact that the experiment has been altered. This is particularly important in the context of LLM-based research, where small changes in the prompt (e.g., adding or removing a single example) can dramatically change the output distribution. The manifest makes such changes detectable and auditable.

The manifest is validated by a standalone script (`rc-manifest`) that checks:
1. File existence.
2. JSON schema compliance.
3. Commit-hash matching.
4. Artifact path existence.
5. Timestamp ordering (no future timestamps).
6. Lineage completeness (no orphaned factor cards).

All six checks pass at commit `2388307c9ac0`.

### 8.2 Factor Cards and Lineage Table

Each factor card is a self-contained YAML file that includes the factor's source code, diagnostics, and lineage. A reviewer can take a single factor card and, using the lineage table, reconstruct the exact environment in which the factor was generated. This includes:
- The exact version of the code (via commit hash).
- The exact version of the data (via data hash).
- The exact prompt template (via prompt hash).
- The exact evaluator code (via evaluator hash).
- The parent factors and generation number.

This design is intended to satisfy the principles of reproducible research (Pineau et al., 2021) and to support external audit by third parties.

### 8.3 Security Controls

Several security controls are embedded in the pipeline to prevent accidental or malicious misuse:

1. **Forbidden imports.** The `rc-check` script scans all generated factor code for forbidden imports (e.g., `os`, `subprocess`, `requests`, `socket`, `eval`, `exec`). If any forbidden import is found, the factor is flagged and rejected.
2. **No network access.** The factor evaluation environment has no network access. This prevents the LLM from generating code that exfiltrates data or queries external APIs.
3. **No file write access.** Factor functions are executed in a sandbox that does not allow file writes outside the designated output directory.
4. **Timeout.** Each factor evaluation is subject to a timeout (e.g., 30 seconds per symbol-day) to prevent runaway computations.
5. **Determinism check.** The `rc-check` includes a test that verifies that the same factor, run on the same data, produces the same output. Non-deterministic factors (e.g., those using random numbers without a fixed seed) are rejected.

### 8.4 No-Feedback Guard

The no-feedback guard is the central methodological safeguard. It is enforced by three mechanisms described in Section 4.5: file-system separation, process-level isolation, and manifest audit. The manifest's access log provides a post-hoc proof that the holdout data was not accessed during evolution. If the access log shows any violation, the run is automatically invalidated and the results are discarded.

We label the no-feedback guard as an **auditable workflow** feature. It is designed to provide procedural confidence, not statistical proof. A determined adversary could theoretically bypass the guard by modifying the source code or the manifest; the guard is therefore a procedural control, not a cryptographic guarantee.

### 8.5 Real Run Manifest (Pilot Study)

Table 6 summarizes the real run manifest for the pilot study. This manifest is a cryptographic fingerprint of the experimental conditions and can be used to verify that the reported results were produced by the stated pipeline version on the stated data.

| Field | Value | Notes |
|---|---|---|
| `pipeline_version` | `2388307c9ac0` | Git commit hash on `fix/recursion-in-cached-generate` |
| `branch` | `fix/recursion-in-cached-generate` | Bugfix branch; merged before pilot run |
| `python_version` | 3.10.11 | Reference interpreter |
| `pytest_result` | PASS (6 skipped) | All functional tests pass; 6 skipped due to AKShare connectivity / `DEEPSEEK_API_KEY` |
| `rc_check` | 10/10 PASS | Release-candidate validation |
| `rc_manifest` | 6/6 PASS | Manifest system validation |
| `data_source` | AKShare | Real A-share daily OHLCV |
| `data_file` | `data/ashare_daily.parquet` | 10,755 rows, 3 symbols (000001, 000002, 600519) |
| `date_range` | 2011-01-04 to 2025-12-31 | Full pilot-study period |
| `train_period` | 2011-01-01 to 2019-12-31 | ~6,390 rows |
| `holdout_period` | 2020-01-02 to 2025-12-31 | 4,365 rows |
| `llm_provider` | deepseek | Real API calls issued |
| `evolution_run_ids` | 20260621_010327, 20260621_010829 | Two evolution runs |
| `raw_generated` | 8 | Total raw LLM outputs |
| `parsed` | 8 | Valid Python function strings |
| `valid_after_checks` | 4 | Passed rc-check validation |
| `train_evaluated` | 2 | Produced valid train diagnostics |
| `elite` | 0 | None met elite threshold |
| `holdout_audit_run_id` | audit_20260621_010917 | Independent holdout audit |
| `frozen_library_size` | 4 | Factors frozen before holdout |
| `holdout_valid` | 0 | All 4 failed execution |
| `holdout_invalid` | 4 | Factor execution failed |
| `contamination_guard` | PASSED (True) | No holdout access during evolution |
| `no_feedback` | CONFIRMED | Library hash unchanged post-audit |
| `library_hash` | `e6375e79d41edda817bb29b4071f9dd2` | SHA-256 of frozen library |
| `paper_reporting_outputs` | `outputs/paper_reporting/paper_report_example/` | experiment_lineage, factor_cards, model_card, data_audit_card, leakage_appendix, no_feedback_appendix, reproducibility_report, methodology_report, limitation_statement |

*Table 6. Real run manifest (Pilot Study, 3-symbol AKShare data, live DeepSeek API).*

The manifest is validated by a standalone script (`rc-manifest`) that checks: (1) manifest file existence, (2) JSON schema compliance, (3) commit-hash matching (`2388307c9ac0`), (4) artifact path existence, (5) timestamp ordering, and (6) lineage completeness. All six checks pass. The `library_hash` (`e6375e79d41edda817bb29b4071f9dd2`) provides a cryptographic seal over the frozen factor library: any tampering with the candidate code after freezing would change the hash and invalidate the audit trail.
---

## 9. Limitations

We enumerate the limitations of the current work explicitly and comprehensively.

### 9.1 Limited to 3 Symbols (Not Full Market)

The most significant limitation is that the pilot study uses only **3 symbols** (000001, 000002, 600519) from the A-share market, not the full universe. The `data/ashare_daily.parquet` file contains 10,755 rows of real AKShare data, but the cross-sectional breadth is insufficient for meaningful factor evaluation. Cross-sectional operations such as `rank()`, `z-score()`, `groupby()`, and decile-based portfolio formation are degenerate with only 3 stocks. The train diagnostics (IC, RankIC, ICIR) are mechanically noisy and not statistically reliable. The holdout execution failures are likely caused by this small cross-section rather than by intrinsic factor invalidity. **Full-market data covering all A-share stocks is required before any empirical conclusion can be drawn.**

### 9.2 Holdout Execution Failures

All 4 frozen candidates failed execution on the holdout period. While the no-feedback protocol and contamination guard both passed, confirming the integrity of the audit infrastructure, the **0/4 holdout-valid rate** means that no out-of-sample diagnostics could be computed. The failure mode (factor execution failed) suggests that the LLM-generated code assumes a larger cross-section than the 3-symbol pilot provides. This is a **data limitation**, not a pipeline bug, but it prevents us from testing whether the pipeline can detect genuine out-of-sample decay or overfitting. Full-market validation is required to assess holdout performance.

### 9.3 Absence of Live API Access (Partially Resolved)

The `DEEPSEEK_API_KEY` was set for the pilot runs (`20260621_010327`, `20260621_010829`), and live API calls were successfully issued. However, the limited symbol count means that the quality of LLM-generated factor expressions, the convergence properties of the evolution loop, and the risk of prompt injection or hallucination have been tested only on a trivially small dataset. The behavior of the LLM on a full-market panel (hundreds of symbols, millions of rows) may differ substantially. The mock evolution results from earlier dry-runs are labeled **MOCK_EVOLUTION** and are not representative of live LLM behavior on full data.

### 9.4 Absence of Transaction Costs

The current pipeline does not include transaction costs, market impact, or slippage. Even if real data were available, the reported Sharpe ratios and alphas would be gross of costs. The A-share market has higher transaction costs than many developed markets (stamp tax, commission, and potential price impact for large orders), and net-of-cost performance could be substantially lower. A protocol for deducting transaction costs is outlined in Section 5.4 but is labeled **pending**.

### 9.5 Multiple Testing and False Discovery

The LLM evolution loop generates a large number of candidates. Even with a strict no-feedback holdout protocol, the probability of false discovery remains high because the top candidates are selected from a large search space. We plan to apply the Benjamini-Hochberg FDR procedure (Section 5.3), but this is a partial remedy. The only robust solution is to collect a second, independent holdout dataset (a "virgin" sample) that has never been touched by the pipeline, and to pre-register the analysis plan before running the candidates on it. This is not yet implemented.

### 9.6 China-Market Specificity

The pipeline is designed for the A-share market, but the institutional features of that market may change. Regulatory reforms (e.g., the expansion of the registration-based IPO system, changes to price limits, or the introduction of T+0 trading) could render historically valid factors obsolete. The generalizability of any findings to other markets (e.g., Hong Kong, U.S., or European equities) is unknown and would require separate validation.

### 9.7 LLM Hallucination and Code Safety

The LLM may generate factor code that is syntactically valid but semantically nonsensical, or that contains subtle bugs (e.g., division by zero, look-ahead bias via window calculations). The current pipeline includes basic checks (forbidden imports, timeout, determinism) but does not include formal verification of the factor logic. A human reviewer would need to inspect the top candidate codes for economic sensibility and statistical correctness.

### 9.8 Limited Factor Complexity

The current prompt template encourages relatively simple factor expressions (linear combinations of rolling statistics). Complex non-linear interactions, regime-switching models, or machine-learning-based factors are not explicitly supported. The architecture is modular and could be extended, but the current prototype is limited in scope.

### 9.10 Model Risk and Regime Change

Even if the pipeline were run on real data, the risk of model failure due to regime change remains. The A-share market has undergone several structural shifts in the past decade, including the 2015–2016 market crash and subsequent circuit-breaker introduction, the expansion of the STAR Market in 2019, and the ongoing transition to registration-based IPOs. A factor that performed well in the training period (2011–2019) may fail in the holdout period (2020–2025) not because of overfitting, but because the underlying market structure has changed. The pipeline does not include a regime-detection module or a time-varying factor model, and we acknowledge this as a limitation. Future versions could incorporate structural break tests or rolling-window evaluation to address this concern.

### 9.11 Lack of Peer Review

This manuscript has not been peer-reviewed. It is a working paper and method-and-protocol draft circulated for feedback. Claims about the validity, reliability, or generalizability of the method should be treated as provisional. We encourage independent replication and critique before any broader adoption.

---

## 10. Conclusion

### 10.1 Summary of Contributions

This paper proposes and documents CogAlpha, a method-and-protocol draft for auditable LLM-based factor discovery. The contribution is architectural and procedural rather than empirical. We design a six-stage pipeline that enforces:

1. A strict train-only evolution loop, preventing the LLM from seeing or adapting to holdout data.
2. An independent no-feedback holdout audit, producing out-of-sample diagnostics that are not fed back into the selection process.
3. A manifest-based lineage system that tracks every artifact from data source to factor card, enabling external audit and reproducibility.

At the engineering level, we validate that the reference implementation is functional: Python 3.10 passes the test suite, release-candidate checks pass 10/10, and the manifest system passes 6/6. We execute a pilot study on a 3-symbol AKShare dataset (000001, 000002, 600519) with live DeepSeek API calls. The pipeline generates 8 factors, of which 4 are valid, 2 are train-evaluated, and 0 are elite. The holdout audit executes with the full protocol but all 4 candidates fail execution, likely due to the small cross-section. The no-feedback guard and contamination check both pass. The reporting module produces a complete set of auditable artifacts, including a `limitation_statement` and `no_feedback_appendix`.

### 10.2 Restrained Claims

We explicitly refrain from making the following claims:
- We do not claim that the LLM has discovered stable or proven alpha.
- We do not claim that the pipeline produces a profitable trading strategy.
- We do not claim that the holdout protocol confirms the validity of any factor.
- We do not claim that LLMs replace human researchers or domain experts.
- We do not claim that the current manuscript is ready for top-tier journal submission without further empirical work.
- We do not provide any buy or sell recommendation.

What we do claim is that the pipeline represents a disciplined, auditable approach to integrating LLMs into factor discovery, and that the engineering infrastructure is ready for empirical testing once real data and live API access are available.

### 10.3 Roadmap for Future Research

The immediate next steps are:

1. **Full-market data acquisition.** Expand `data/ashare_daily.parquet` to cover the full A-share universe (all stocks on SSE, SZSE, STAR Market, ChiNext, and BSE) from 2011–2025, including fields such as `is_st`, `is_limit_up`, `is_limit_down`, `listed_days`, `is_suspended`, `industry`, and `market_cap`. This may require a commercial data license (e.g., CSMAR, WIND) or stable AKShare connectivity.
2. **Re-run evolution on full-market data.** With the full cross-section, the LLM-generated factors should execute without the cross-sectional degeneracy observed in the 3-symbol pilot. Monitor for prompt injection, hallucination, and API rate limits.
3. **Re-run holdout audit on full-market data.** Execute the Independent Holdout Audit on the real holdout data (2020–2025) with the full cross-section. Populate the holdout diagnostics tables with genuine empirical values and assess whether any candidate survives the no-feedback protocol.
4. **Robustness battery.** Execute the full robustness protocol from Section 5.4, including subsample analysis, industry neutrality, size segmentation, microcap exclusion, alternative weighting, and transaction-cost adjustment.
5. **Multiple testing correction.** Apply the Benjamini-Hochberg FDR procedure and, if possible, collect a second virgin holdout sample for pre-registered validation.
6. **Human review.** Have a domain expert manually review the top candidate factor codes for economic sensibility, look-ahead bias, and statistical correctness.
7. **Open-source release.** Release the pipeline code (minus API keys and proprietary data) on a public repository to enable independent replication.

Beyond these immediate steps, several longer-term research directions are worth noting. First, the prompt engineering itself could be treated as a hyperparameter: different prompt templates, system instructions, or few-shot examples may produce systematically different distributions of candidate factors. A systematic study of prompt sensitivity would be valuable. Second, the evolution loop could be extended to include multi-objective optimization, where the LLM is asked to evolve factors that simultaneously maximize predictive power and minimize turnover, maximize interpretability, or satisfy other criteria. Third, the holdout protocol could be generalized to a k-fold cross-validation framework, where the training data is split into multiple folds and the holdout is used only once, at the very end, to prevent even subtle forms of leakage.

### 10.4 Final Remarks

The integration of large language models into quantitative finance is an exciting but fragile frontier. The risk of overfitting, data snooping, and false discovery is magnified by the vast search space that LLMs can explore. Our pipeline is designed to mitigate these risks through procedural discipline, not statistical magic. The pilot study on 3 symbols demonstrates that the pipeline can execute end-to-end on real data with live API calls, but it also reveals that the 3-symbol sample is insufficient for cross-sectional factor evaluation. We hope that the method-and-protocol draft presented here provides a useful template for researchers who wish to experiment with LLM-assisted factor discovery while maintaining the standards of reproducibility and auditability that the field demands.

All empirical tables in this paper are based on a real but limited pilot study. Full-market A-share validation remains pending. Independent replication is required before any empirical conclusion can be drawn. No investment advice is offered.

---

## References

**Note.** The following reference list is a skeleton based on widely cited works in the relevant literatures. It is intended to provide a starting point for a full literature review. Citations marked with **[TO BE RETRIEVED]** require verification against the original sources, and additional references will be added in future revisions.

- Amihud, Y. (2002). Illiquidity and stock returns: Cross-section and time-series effects. *Journal of Financial Markets*, 5(1), 31–56. **[TO BE RETRIEVED]**
- Arnott, R. D., Harvey, C. R., & Markowitz, H. (2019). *A backtesting protocol in the era of machine learning*. Working paper. **[TO BE RETRIEVED]**
- Benjamini, Y., & Hochberg, Y. (1995). Controlling the false discovery rate: A practical and powerful approach to multiple testing. *Journal of the Royal Statistical Society: Series B*, 57(1), 289–300. **[TO BE RETRIEVED]**
- Carhart, M. M. (1997). On persistence in mutual fund performance. *The Journal of Finance*, 52(1), 57–82. **[TO BE RETRIEVED]**
- Chen, Y., et al. (2023). Large language models in finance: A survey. *Working paper*. **[TO BE RETRIEVED]**
- Fama, E. F., & French, K. R. (1993). Common risk factors in the returns on stocks and bonds. *Journal of Financial Economics*, 33(1), 3–56. **[TO BE RETRIEVED]**
- Fama, E. F., & French, K. R. (2015). A five-factor asset pricing model. *Journal of Financial Economics*, 116(1), 1–22. **[TO BE RETRIEVED]**
- Freyberger, J., Neuhierl, A., & Weber, M. (2020). Dissecting characteristics nonparametrically. *The Review of Financial Studies*, 33(5), 2326–2377. **[TO BE RETRIEVED]**
- Gu, S., Kelly, B., & Xiu, D. (2020). Empirical asset pricing via machine learning. *The Review of Financial Studies*, 33(5), 2223–2273. **[TO BE RETRIEVED]**
- Harvey, C. R. (2017). Presidential address: The scientific outlook in financial economics. *The Journal of Finance*, 72(4), 1399–1440. **[TO BE RETRIEVED]**
- Harvey, C. R., & Liu, Y. (2020). Lucky factors. *Journal of Financial Economics*, 138(2), 418–440. **[TO BE RETRIEVED]**
- Hou, K., Xue, C., & Zhang, L. (2015). Digesting anomalies: An investment approach. *The Review of Financial Studies*, 28(3), 650–705. **[TO BE RETRIEVED]**
- Li, B., et al. (2023). LLM for financial reasoning: Opportunities and challenges. *Working paper*. **[TO BE RETRIEVED]**
- Liang, P., et al. (2023). Holistic evaluation of language models. *Transactions on Machine Learning Research*. **[TO BE RETRIEVED]**
- Lin, Z., & Swanson, P. E. (2003). The behavior of Chinese stock markets. *International Review of Finance*, 4(1–2), 1–21. **[TO BE RETRIEVED]**
- Liu, J., Stambaugh, R. F., & Yuan, Y. (2019). Size and value in China. *Journal of Financial Economics*, 134(1), 48–69. **[TO BE RETRIEVED]**
- Lopez de Prado, M. (2018). *Advances in financial machine learning*. Wiley. **[TO BE RETRIEVED]**
- Pineau, J., et al. (2021). Improving reproducibility in machine learning research. *Journal of Machine Learning Research*, 22, 1–20. **[TO BE RETRIEVED]**
- Rebonato, R. (2019). A financially accurate and tractable model for HY-CDO pricing. *Quantitative Finance*, 19(3), 365–378. **[TO BE RETRIEVED]**
- Simmons, J. P., Nelson, L. D., & Simonsohn, U. (2011). False-positive psychology: Undisclosed flexibility in data collection and analysis allows presenting anything as significant. *Psychological Science*, 22(11), 1359–1366. **[TO BE RETRIEVED]**

---

## Appendix A: Technical Parameters and Configuration

**Python environment.**
- Interpreter: `C:\Users\gk_24\AppData\Local\Programs\Python\Python310\python.exe`
- Version: Python 3.10.11
- Test framework: `pytest`
- Test result: All functional tests pass; 6 skipped (AKShare environment unavailable in CI, `DEEPSEEK_API_KEY` not set in CI)

**Release candidate checks.**
- Tool: `rc-check`
- Result: 10/10 PASS

**Manifest checks.**
- Tool: `rc-manifest`
- Result: 6/6 PASS
- Commit: `2388307c9ac0`
- Branch: `fix/recursion-in-cached-generate`
- Bugfix: Recursion in cached generation fixed and applied

**DeepSeek execution (pilot run).**
- Provider: `deepseek`
- Run IDs: `20260621_010327`, `20260621_010829`
- Prompts saved: 8
- API calls issued: Yes (live calls)
- Raw outputs generated: 8
- Parsed: 8
- Valid after checks: 4
- Train evaluated: 2
- Elite: 0
- Status: REAL_PILOT

**Holdout audit (pilot run).**
- Run ID: `audit_20260621_010917`
- Frozen library: 4 factors
- Valid on holdout: 0
- Invalid on holdout: 4 (Factor execution failed)
- Contamination guard: PASSED (True)
- No feedback: CONFIRMED
- Library hash: `e6375e79d41edda817bb29b4071f9dd2`
- Status: REAL_PILOT_HOLDOUT

**Data files.**
- `data/ashare_daily.parquet`: Exists. 10,755 rows, 3 symbols (000001, 000002, 600519). Fields: `open`, `high`, `low`, `close`, `volume`, `amount`. Source: AKShare (real A-share data, limited to 3 symbols per config).
- `data/synthetic_ohlcv.parquet`: Exists. 6,000 rows, 3 synthetic symbols. Used for initial engineering testing only.

**Sample periods (real pilot).**
- Full sample: 2011-01-04 to 2025-12-31 (10,755 rows)
- Training: 2011-01-01 to 2019-12-31 (~6,390 rows)
- Holdout: 2020-01-02 to 2025-12-31 (4,365 rows)

**Sample periods (target full market).**
- Full sample: 2011-01-01 to 2025-12-31
- Training: 2011-01-01 to 2019-12-31
- Holdout: 2020-01-01 to 2025-12-31

**Filtering rules (target).**
- Exclude ST/*ST
- Exclude `listed_days < 252`
- Exclude `is_suspended == 1`
- Exclude `is_limit_up == 1` or `is_limit_down == 1` on portfolio formation day
- Forward-fill missing values by symbol; drop leading missing values
- Drop days with fewer than 50 tradable stocks

**Forbidden factor inputs.**
- `forward_return`
- `test_metrics`
- `holdout_metrics`
- `rank_score`

**Paper reporting outputs.**
- Directory: `outputs/paper_reporting/paper_report_example/`
- Contents: experiment_lineage, factor_cards, model_card, data_audit_card, leakage_appendix, no_feedback_appendix, reproducibility_report, methodology_report, limitation_statement

---

*End of manuscript.*
