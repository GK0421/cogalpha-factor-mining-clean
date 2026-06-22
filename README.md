# CogAlpha Factor Mining - Stage18

## Project Overview

This repository contains the **Stage18** out-of-sample (OOS) validation pipeline for a China A-share alpha factor mining project. Stage18 evaluates 107 candidate factors across a 5-year period (2020-2024), applying direction correction, low-memory evaluation, and strict OOS validation to identify elite factors ready for portfolio construction.

## What Stage18 Does

1. **Direction Correction**: Automatically fixes factors with negative in-sample (IS) RankIC by multiplying by -1
2. **Low-Memory OOS Validation**: Evaluates all factors in IS, OOS, and full periods using pure NumPy with chunked processing
3. **Composite Scoring**: Combines OOS RankIC, Sharpe, monthly stability, monotonicity, coverage, and turnover
4. **Elite Tiering**: Classifies factors into Strict Elite (7), Candidate Elite (30), and Rejected (70)
5. **Anomaly Diagnosis**: Deep-dive on factors showing statistical conflicts (e.g., fac_s17_141)
6. **Family Deduplication**: Prevents over-concentration in same-family factors

## Data Availability

**Original market data is NOT included in this repository.**

To reproduce Stage18, you need:
- A-share daily market data (2020-2024) with the following columns:
  - `symbol`: stock ticker
  - `trade_date`: trading date
  - `open`, `high`, `low`, `close`, `pre_close`: price data
  - `pct_chg`: percentage change
  - `vol`, `amount`: volume and turnover
  - `basic_turnover_rate`: turnover rate
  - `basic_pe`, `basic_pb`: valuation ratios
  - `basic_total_mv`, `basic_circ_mv`: market capitalization

Recommended data sources: Tushare, iFinD, Wind, BaoStock

## How to Run Stage18

```bash
# Step 1: Direction correction
python -u scripts_local/evolution_stage18_direction_oos_validation.py run --stage direction_fix

# Step 2: Low-memory OOS evaluation (all factors)
python -u scripts_local/evolution_stage18_direction_oos_validation.py run --stage evaluate_lowmem --version direction_fixed --all-factors

# Step 3: Diagnose anomaly factors (optional)
python -u scripts_local/evolution_stage18_direction_oos_validation.py diagnose --factor fac_s17_141

# Step 4: Generate leaderboard and figures
python -u scripts_local/evolution_stage18_direction_oos_validation.py run --stage leaderboard_figures

# Step 5: Generate final report
python -u scripts_local/evolution_stage18_direction_oos_validation.py run --stage report
```

## Low Memory Mode

Stage18 uses a low-memory evaluation mode that avoids pandas groupby operations and processes data in chunks. This is suitable for systems with 16GB RAM or less. Set environment variables before running:

```bash
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export PYTHONHASHSEED=20260622
```

## Key Results

- **Strict Elite**: 7 factors (exceeds threshold of 3)
- **OOS Strongest**: fac_s17_049 / dollar_volume_5d (RankIC 5.50%, Sharpe 3.04)
- **Anomaly Factor**: fac_s17_141 (short_term_reversal) - not a bug, but market regime conflict
- **Recommendation**: Proceed to Stage19-A with factor decorrelation as first step

## Stage19 Roadmap

**Stage19-A: Portfolio Construction & OOS Backtest**
1. Merge strict and candidate elite pools
2. Compute factor correlation matrix
3. Remove intra-family duplicates (VIF or clustering)
4. Build equal-weight, ICIR-weighted, and Sharpe-weighted portfolios
5. Apply low-turnover constraints
6. Backtest on 2023-2024 OOS period
7. Evaluate portfolio returns, drawdown, turnover, and IC

## Disclaimer

- **Research Only**: This project is for educational and research purposes. It does NOT constitute investment advice.
- **No Warranty**: Past performance of factors does not guarantee future results.
- **Data Licensing**: Users are responsible for obtaining their own market data from licensed providers.
- **No Financial Data**: This repository does not contain any original financial market data.

## License

MIT License - See LICENSE file for details.
