# Stage22-R-J: Relation to Stage21.7 Archive

## 1. Stage21.7 Conclusion Is NOT Revoked

The Stage21.7 verdict of **Research Strong / Production Reject** remains authoritative for the original CogAlpha pipeline.

Stage21.7 produced:
- Best production Sharpe: 0.66 at 30bps
- Alpha Quality Score: 71.2/100
- Status: REJECT_PRODUCTION
- Go-live: NOT ALLOWED

## 2. Stage22-R Is a New Experimental Branch

Stage22-R is a **separate experimental branch** that tests whether a production-first redesign can succeed where the original pipeline failed.

- Different factor pool (top 15 from Stage17/18, not just top 5)
- Different selection criteria (production-first, not research-first)
- Different portfolio structures (tested combined, rank-average, etc.)
- Walk-forward validation instead of single IS/OOS

## 3. If Stage22-R Succeeds

A successful Stage22-R result would indicate that the **redesign approach** has candidate value. It would NOT automatically override Stage21.7 because:
- OOS 2023-2024 is no longer pristine (used in prior stages)
- Walk-forward can still overfit to the specific time periods
- The result would need independent external validation on a new holdout period

## 4. If Stage22-R Fails

A failed Stage22-R result **reinforces** the Stage21.7 Production Reject verdict. It demonstrates that even with a larger factor pool, production-first selection criteria, and walk-forward validation, the underlying alpha signal is still insufficient for production trading.

## 5. GitHub Public Archive

The public-safe release from Stage21.7 must remain unchanged. It documents the original pipeline's failure and serves as a research methodology reference and negative example for production transfer.

## 6. No Mixing of Results

Stage22-R results must be clearly labeled as **experimental redesign** and must not be mixed with Stage21.7 results. If any Stage22-R result is published, it must include clear reference to Stage21.7 as the original pipeline and all appropriate caveats about OOS reuse and overfitting risk.

---

*Stage22-R is an experiment, not a revision.*
