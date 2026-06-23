> **Disclaimer**: 本结果仅为工程验证和研究探索，不构成投资建议。

# Factor Audit Report

Generated at: 2026-06-21T01:42:13.740983+00:00

## Summary
- Total factors: 8
- Elite: 0
- Valid: 2
- Invalid: 6

## Factor Table
| factor_id | agent_id | status | composite_score | ic | rankic | icir | rankicir | errors |
|-----------|----------|--------|-----------------|-----|--------|------|----------|--------|
| exp_33e2e22b | exp | invalid |  |  |  |  |  | Invalid signature |
| exp_428502b0 | exp | valid |  | 0.003221 | 0.002918 | 0.004676 | 0.003937 | none |
| exp_920089ff | exp | valid |  | 0.027805 | 0.009204 | 0.036494 | 0.012307 | none |
| exp_8140e780 | exp | invalid |  |  |  |  |  | Invalid signature |
| exp_9bd73bff | exp | invalid |  |  |  |  |  | Invalid signature |
| exp_de9e883e | exp | invalid |  |  |  |  |  | Invalid signature |
| exp_95e8408a | exp | invalid |  |  |  |  |  | evaluation_error: ValueError: min_periods 22 must be <= window 21 |
| exp_fea0d5c6 | exp | invalid |  |  |  |  |  | evaluation_error: ValueError: min_periods 10 must be <= window 5 |

## Classification
- **Elite**: Top-performing factors with composite_score > 0.15 and passed all checks.
- **Valid**: Factors that passed all checks but did not meet elite threshold.
- **Invalid**: Factors that failed syntax, quality, leakage, or evaluation checks.
