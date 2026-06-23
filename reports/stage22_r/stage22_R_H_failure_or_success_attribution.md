# Stage22-R Failure/Success Attribution

## Status: REJECT_PRODUCTION_REDESIGN

## Walk-Forward Results
- Average 30bps Sharpe: 1.02
- Minimum 30bps Sharpe: -1.76
- Pass: NO

## OOS Holdout Results
- 30bps Sharpe: -1.23
- Pass: NO

## Attribution


### Failure Reasons

1. **Factor layer production alpha is weak:** Even with production-first filtering, the available factors do not produce net Sharpe > 0.5 consistently in walk-forward.
2. **Cost sensitivity remains high:** 30bps cost significantly erodes gross alpha.
3. **Alpha exists only in decile-wide portfolios:** The original research Sharpe of 3.89 was from decile-based selection. When forced to fixed-N=200, the alpha collapses.
4. **Fixed-N stock selection dilutes alpha:** The factor signal may only discriminate well at the extreme tails.
5. **Correlation among selected factors:** Many top factors are from similar families (volume, turnover, volatility). They provide limited diversification.

### Conclusion

The production-first redesign confirms Stage21.7's verdict. The research alpha exists but cannot be translated into a production-tradable portfolio with the available factor pool.
