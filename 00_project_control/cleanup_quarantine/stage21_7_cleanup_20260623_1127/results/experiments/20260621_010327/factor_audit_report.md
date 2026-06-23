> **Disclaimer**: 本结果仅为工程验证和研究探索，不构成投资建议。

# Factor Audit Report

Generated at: 2026-06-21T01:05:01.438471+00:00

## Summary
- Total factors: 8
- Elite: 0
- Valid: 2
- Invalid: 6

## Factor Table
| factor_id | agent_id | status | composite_score | ic | rankic | icir | rankicir | errors |
|-----------|----------|--------|-----------------|-----|--------|------|----------|--------|
| exp_c9883188 | exp | invalid |  |  |  |  |  | Invalid signature |
| exp_ca019692 | exp | valid |  | 0.003221 | 0.002918 | 0.004676 | 0.003937 | none |
| exp_5060e235 | exp | valid |  | 0.027805 | 0.009204 | 0.036494 | 0.012307 | none |
| exp_fca98ea7 | exp | invalid |  |  |  |  |  | Invalid signature |
| exp_a3a4923c | exp | invalid |  |  |  |  |  | Future info leakage detected: future |
| exp_9023263d | exp | invalid |  |  |  |  |  | evaluation_error: ValueError: min_periods 22 must be <= window 21 |
| exp_a9361d56 | exp | invalid |  |  |  |  |  | Invalid signature |
| exp_3b728b17 | exp | invalid |  |  |  |  |  | Invalid signature |

## Classification
- **Elite**: Top-performing factors with composite_score > 0.15 and passed all checks.
- **Valid**: Factors that passed all checks but did not meet elite threshold.
- **Invalid**: Factors that failed syntax, quality, leakage, or evaluation checks.
