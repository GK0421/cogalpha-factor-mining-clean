# DEPRECATED RESULTS REGISTER

## CogAlpha Factor Mining — Stage21.7 Final Archive

This document registers all results that are **deprecated**, **superseded**, or **not authorized for production citation**.

---

## 1. P10_Original (Stage19 P10_Original Portfolio)

- **Reason:** Uses OOS RankIC weights in portfolio construction (forward-looking leakage)
- **Status:** Leakage reference only — may be cited as a negative example in methodology papers
- **Authorization:** **NOT** to be cited as a valid production result
- **Replacement:** Stage19 P10_CANONICAL (no leakage, decile-based, research-only)

---

## 2. Stage21 Old Production Simulation

- **Reason:** Contains a critical cost calculation bug
- **Error:** Fixed 30bps deducted on every rebalance regardless of turnover
- **Correct model:** Transaction cost = avg_turnover × cost_bps / 10,000
- **Status:** DEPRECATED — superseded by Stage21.5 and Stage21.6
- **Impact:** Sharpe was underestimated by ~95% due to the bug

---

## 3. Stage19 / Stage20 Research Sharpe

- **Reason:** Research layer only, not tradable
- **Stage19 P10_CANONICAL Sharpe = 3.89:** Decile-based, no cost, not fixed-N
- **Stage20 Rolling_Sharpe Sharpe = 3.34:** IS-trained weights, walk-forward but still research-grade
- **Status:** May be cited as **research alpha evidence**, but **never** as production tradable Sharpe
- **Important:** These are not live-trading results

---

## 4. Stage21.5 Corrected Combined-Factor Result

- **Status:** Bridge diagnostic result
- **Sharpe = 1.23 at 30bps (weekly):** Shows the cost bug fix effect
- **Authorization:** May be cited as a diagnostic milestone, but **not** the final production result
- **Replacement:** Stage21.6 is the definitive production validation

---

## 5. Stage21.6 Production Portfolio-of-Portfolios

- **Status:** Final production validation attempt
- **Best production Sharpe = 0.66 at 30bps:** Combined baseline, weekly, N=200
- **PoFP Sharpe = 0.01–0.45 at 30bps:** Portfolio-of-portfolios does not outperform combined factor
- **Final status:** REJECT_PRODUCTION
- **Authorization:** This is the definitive production result. It proves the alpha does not survive production constraints.

---

## Summary Table

| Result | Sharpe | Status | Citable? |
|--------|--------|--------|----------|
| P10_Original | ~3.5 | Leakage | NO |
| Stage21 old combined | 0.05 | Deprecated bug | NO |
| Stage19 P10_CANONICAL | 3.89 | Research only | As research only |
| Stage20 Rolling | 3.34 | Research only | As research only |
| Stage21.5 combined | 1.23 | Diagnostic | As diagnostic only |
| Stage21.6 combined | 0.66 | Production reject | YES (as reject evidence) |
| Stage21.6 PoFP | 0.01–0.45 | Production reject | YES (as reject evidence) |

---

*This register is authoritative. No deprecated result may be cited without referencing this register.*
