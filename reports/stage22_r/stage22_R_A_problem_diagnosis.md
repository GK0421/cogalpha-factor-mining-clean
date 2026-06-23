# Stage22-R-A: Problem Diagnosis ¡ª Why Production Transfer Failed

## 1. Why Stage19 Research Sharpe Cannot Be Productionized

**Decile-based ¡Ù Fixed-N based.**

- Stage19 P10_CANONICAL Sharpe = 3.89 uses decile selection (~10% of universe per leg, ~400+ stocks per leg).
- Fixed-N selection (e.g., N=200) forces inclusion of marginal stocks where the signal is weak or noisy.
- Sharpe drops from 3.89 ¡ú ~0.66 (Stage21.6) ¡ú still < 1.5.

## 2. Why Stage21.6 PoFP Failed

**Portfolio-of-portfolios structure does not add value.**
- PoFP independently ranks each factor ¡ú selects N stocks per factor ¡ú aggregates.
- Creates a diluted portfolio with ~1,400 unique stocks.
- The combined factor (single cross-sectional rank) is more cost-efficient.

## 3. Why Combined Factor Is Superior to PoFP

- Lower turnover, higher concentration, better cost efficiency.

## 4. Why Cost Is the Core Constraint

- Gross alpha (0bps) Sharpe ¡Ö 1.7 for combined factor.
- At 30bps cost: net Sharpe ¡Ö 0.66.
- Cost erodes ~60% of gross Sharpe.
- For viability, gross Sharpe must be > 2.5 to survive 30bps cost and still achieve > 1.5 net Sharpe.
- Current factor pool does not achieve this.

## 5. Why Fixed-N Alpha Decay

- Decile: top 10% of ~4000 stocks = ~400 stocks per leg.
- Fixed-N=200: only top 200 stocks per leg.
- The signal is not uniformly distributed; it decays from the extreme tail.

## 6. Why Continuing to Tune the Old 5 Factors Is Pointless

- The original 5 factors (fac_s17_024, 084, 116, 118, 130) were the best from a narrow pool.
- fac_s17_024 (reversal_max_2d) is the dominant contributor but is a very short-term signal with high turnover.
- No combination of these 5 factors can produce gross Sharpe > 2.5 under fixed-N constraints.

## 7. Why Production-First Redesign Is Necessary (But Challenging)

- The original pipeline optimized for research Sharpe (decile, no cost).
- A production-first approach must optimize for net Sharpe after cost, with fixed-N constraints, from the start.
- This requires: a larger, more diverse factor pool; lower-turnover signals; better cost-efficiency; possibly more stocks.
- Even with redesign, if the underlying signal is weak, the result will still be REJECT.

---

*This diagnosis is based on empirical results from Stage19 through Stage21.6 and Stage22-R.*
