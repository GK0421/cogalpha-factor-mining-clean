# Missing Evidence Checklist

This document provides an exhaustive checklist of all evidence that is currently **missing** from the CogAlpha project. It is updated to reflect the current state of the repository. **Nothing on this list is claimed as completed.**

---

## Data & Infrastructure

1. **Real A-share full-market data not connected.**
   - Status: ⚠️ Partially done. `data/ashare_daily.parquet` exists (10,755 rows, 3 symbols).
   - Full-market coverage (5000+ stocks) is still pending.

2. **`data/ashare_daily.parquet` exists but is limited.**
   - Status: ⚠️ Downloaded (10,755 rows, 3 symbols: 000001, 000002, 600519).
   - Full-market expansion is still pending.

3. **Real A-share full-market coverage (5000+ stocks) not verified.**
   - Status: ❌ Cannot verify without real data.
   - Required for: External validity claim, market coverage.

4. **Daily forward return (1, 5, 10, 20 days) not verified on real data.**
   - Status: ❌ Forward return computation is defined but not tested on real prices.
   - Required for: Train evaluation, holdout audit.

---

## LLM & Evolution

5. **Real DeepSeek API executed.**
   - Status: ⚠️ Executed (Run IDs: 20260621_010327, 20260621_010829).
   - Generated 8 raw factors, 4 valid, 2 evaluated.
   - Holdout execution failed for all factors (likely due to 3-symbol sample).

6. **Real train-only evolution executed.**
   - Status: ⚠️ Executed with real DeepSeek API.
   - 8 raw outputs generated, 4 passed quality + leakage, 2 evaluated on train.
   - Elite pool: 0 factors (none met composite_score > 0.15).

7. **Real train evaluator completed.**
   - Status: ⚠️ Executed on 2 valid factors.
   - IC range: 0.003 to 0.028; RankIC range: 0.003 to 0.009.
   - No elite factors identified.

8. **Real independent holdout audit completed.**
   - Status: ⚠️ Executed (Audit ID: audit_20260621_010917).
   - 4 factors frozen, 0 valid on holdout (all execution failed).
   - Contamination guard: PASSED. No feedback: CONFIRMED.
   - Library hash unchanged: e6375e79d41edda817bb29b4071f9dd2.

---

## Robustness & Comparison

9. **Baseline comparison not completed.**
   - Status: ❌ No comparison to Fama-French, Carhart, or Q-factors.
   - Required for: Any top-journal submission.

10. **Transaction cost robustness not completed.**
    - Status: ❌ Cost model not implemented; turnover not computed.
    - Required for: Implementability, real-world relevance.

11. **Industry / size neutralization needs real data verification.**
    - Status: ❌ Code scaffolds exist but not tested on real data.
    - Required for: Robustness, internal validity.

12. **Multiple testing correction not completed.**
    - Status: ❌ FDR, Bonferroni, Holm methods not applied to real results.
    - Required for: Statistical validity.

13. **PBO / deflated Sharpe not completed.**
    - Status: ❌ No backtest results to compute PBO on.
    - Required for: Overfitting correction.

---

## Literature & Writing

14. **Literature retrieval not completed.**
    - Status: ❌ List of 10 topics exists; no papers retrieved or synthesized.
    - Required for: Introduction, related work, positioning.

15. **Real factor family economic interpretation not verified.**
    - Status: ❌ Factor families are defined conceptually; no real factors exist to interpret.
    - Required for: Economic mechanism discussion.

---

## Summary Count

| Category | Completed | Partial | Missing | Total |
|----------|-----------|---------|---------|-------|
| Data & Infrastructure | 0 | 2 | 2 | 4 |
| LLM & Evolution | 0 | 4 | 0 | 4 |
| Robustness & Comparison | 0 | 0 | 5 | 5 |
| Literature & Writing | 0 | 0 | 2 | 2 |
| **Grand Total** | **0** | **6** | **9** | **15** |

**Completed items: 0 out of 15.**
**Partially completed: 6 out of 15.**
**Missing items: 9 out of 15.**

**Note:** The full pipeline (data → LLM → evaluation → holdout audit → reporting) has been executed end-to-end with real API and real data. However, the pilot results are limited (3 symbols, weak IC, 0 holdout-valid factors). The codebase architecture is complete, but the empirical evidence is insufficient for journal submission.

---

*Status: Updated in current session. Will be revised after each execution phase.*
