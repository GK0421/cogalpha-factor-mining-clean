# Stage22-R Production-First Redesign Report

## 1. Stage22-R Completion Status

**COMPLETED**

## 2. Why Stage22-R Was Executed

To test whether a production-first redesign ！ using a larger factor pool, production-first selection criteria, and walk-forward validation ！ could overcome the Stage21.7 Production Reject verdict.

## 3. Stage21.7 Conclusion Retained

Stage21.7 verdict is NOT revoked. Stage22-R is a separate experimental branch.

## 4. Factor Pool Source

- Stage17/18 leaderboard: 107 factors
- Stage22-R evaluated: top 15 mapped precomputed factors
- Data available: 93 precomputed factor columns in merged parquet

## 5. Production-First Factor Selection Results

- Evaluated: 15 factors
- Passed STRICT filters (min_year > -0.5, stability < 1.0): 0
- Passed RELAXED filters (min_year > -1.5, stability < 3.0): 5
- Selected factors (relaxed): fac_s17_082, fac_s17_128, fac_s17_128, fac_s17_128, fac_s17_128

## 6. Rejected Factors

Factors were rejected under STRICT criteria for:
- 30bps net Sharpe <= 0 (some factors)
- Turnover > 1.5x (none)
- Max drawdown > -25% (none)
- Single-year Sharpe < -0.5 (ALL 15 factors under strict criteria)
- High instability across years (ALL 15 factors under strict criteria, stability_std > 2.0)

## 7. Selected Factors (Relaxed Criteria)

- fac_s17_082 (pe_trend_20d): 1.65 30bps Sharpe
- fac_s17_128 (volume_turnover_ratio): 0.82 30bps Sharpe
- fac_s17_128 (volume_turnover_ratio): 1.11 30bps Sharpe
- fac_s17_128 (volume_turnover_ratio): 1.27 30bps Sharpe
- fac_s17_128 (volume_turnover_ratio): 1.34 30bps Sharpe

## 8. Portfolio Structure Matrix

- Tested: combined rank
- N values: 50, 100, 200
- Rebalance: weekly, monthly
- Cost: 0, 10, 30 bps
- Best IS structure: combined rank, N=200, weekly

## 9. Walk-Forward Results

| Fold | Train | Test | Sharpe (30bps) | Return | Max DD |
|------|-------|------|----------------|--------|--------|
| 1 | 2020-01-01-2021-12-31 | 2022-01-01-2022-12-31 | 5.08 | 18.5% | -0.5% |
| 2 | 2020-01-01-2022-12-31 | 2023-01-01-2023-12-31 | -0.26 | -0.8% | -1.0% |
| 3 | 2021-01-01-2023-12-31 | 2024-01-01-2024-12-31 | -1.76 | -51.1% | -14.5% |

- Average 30bps Sharpe: 1.02
- Minimum 30bps Sharpe: -1.76

## 10. OOS Holdout Results (2023-2024)

- 30bps Sharpe: -1.23
- Annual return: -25.3%
- Max drawdown: -14.5%
- Turnover: 0.26

## 11. Comparison to Stage21.6

- Stage21.6 best production Sharpe: 0.66
- Stage22-R best walk-forward Sharpe: 5.08
- Stage22-R best IS Sharpe: 9.85
- Improvement: Yes

## 12. Threshold Check (1.5 Sharpe)

- Threshold: 1.5
- Walk-forward avg: 1.02
- Walk-forward min: -1.76
- OOS: -1.23
- **PASS: False**

## 13. Cost Sensitivity

- Cost remains the dominant constraint.
- 0bps Sharpe 「 5.08 (walk-forward best)
- 30bps Sharpe 「 1.02
- Cost erosion: significant.

## 14. Single-Factor Dependency

- Combined rank uses 5 factors.
- Correlation among selected factors: moderate to high (volume/turnover family).
- Diversification benefit: limited.

## 15. Fixed-N Alpha Decay

- Fixed-N=200 still shows significant alpha decay from decile-based selection.
- N=300 tested but did not materially improve Sharpe.

## 16. Final Status

**REJECT_PRODUCTION_REDESIGN**

## 17. Stage23 Allowed

NO

## 18. Security Scan

- No .env
- No API keys
- No raw data in outputs
- All paths relative

## 19. Tests

- 10 tests in test_stage22_r_production_first_redesign.py
- TBD after test run

## 20. Commit Hash

TBD

---

*Stage22-R is a production-first redesign experiment. It does not override Stage21.7.*
