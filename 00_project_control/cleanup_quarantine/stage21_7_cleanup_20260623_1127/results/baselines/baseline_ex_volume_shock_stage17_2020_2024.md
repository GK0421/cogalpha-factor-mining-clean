# Stage 17 Baselines Excluding volume_shock

Generated: 2026-06-21T22:09:18

`volume_shock` is excluded because Stage 17 audit marked it INVALID.

| factor   |          ic |    rank_ic |     tstat |     pvalue |   n_dates |   n_firm_days |   long_short_return |    sharpe |   coverage |
|:---------|------------:|-----------:|----------:|-----------:|----------:|--------------:|--------------------:|----------:|-----------:|
| momentum | -0.0118792  | -0.0295671 | -2.88972  | 0.00392645 |      1179 |       5537804 |          -0.146931  | -1.38166  |   0.979722 |
| reversal |  0.00985668 |  0.0252192 |  2.59462  | 0.00958558 |      1194 |       5620502 |           0.114531  |  1.18195  |   0.9942   |
| pb       | -0.00150204 | -0.0327755 | -1.63745  | 0.101802   |      1185 |       5559915 |          -0.0474649 | -0.627191 |   0.983536 |
| size     | -0.0110457  | -0.01383   | -2.89189  | 0.00389927 |      1185 |       5601757 |          -0.102432  | -1.14341  |   0.990988 |
| value    |  0.00216513 |  0.0327755 |  0.644807 | 0.519177   |      1185 |       5559915 |           0.0475032 |  0.627711 |   0.983536 |

CSV: `results\baselines\baseline_ex_volume_shock_stage17_2020_2024.csv`
Figure: `results\baselines\baseline_ex_volume_shock_stage17_2020_2024.png`