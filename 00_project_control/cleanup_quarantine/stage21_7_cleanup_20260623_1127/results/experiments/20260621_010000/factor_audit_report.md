> **Disclaimer**: 本结果仅为工程验证和研究探索，不构成投资建议。

# Factor Audit Report

Generated at: 2026-06-21T01:01:45.728438+00:00

## Summary
- Total factors: 8
- Elite: 0
- Valid: 4
- Invalid: 4

## Factor Table
| factor_id | agent_id | status | composite_score | ic | rankic | icir | rankicir | errors |
|-----------|----------|--------|-----------------|-----|--------|------|----------|--------|
| exp_a9369b51 | exp | invalid |  |  |  |  |  | Invalid signature |
| exp_4caa5e63 | exp | valid |  | 0.003221 | 0.002918 | 0.004676 | 0.003937 | none |
| exp_6a75db74 | exp | valid |  | -0.005531 | -0.001079 | -0.008273 | -0.00157 | none |
| exp_ef9c7738 | exp | invalid |  |  |  |  |  | Invalid signature |
| exp_cb000630 | exp | valid |  | 0.034745 | 0.02751 | 0.047959 | 0.037716 | none |
| exp_018ff67d | exp | invalid |  |  |  |  |  | Invalid signature |
| exp_fe4c6e5f | exp | valid |  | -0.023425 | -0.013607 | -0.035569 | -0.019638 | none |
| exp_b6415ade | exp | invalid |  |  |  |  |  | evaluation_error: ValueError: min_periods 30 must be <= window 20 |

## Classification
- **Elite**: Top-performing factors with composite_score > 0.15 and passed all checks.
- **Valid**: Factors that passed all checks but did not meet elite threshold.
- **Invalid**: Factors that failed syntax, quality, leakage, or evaluation checks.
