# Data Cleaning Audit

## Purpose

This document records the data quality checks and cleaning procedures applied to A-share panel data before factor evaluation. The `PanelSchemaValidator` is the first gate in the pipeline; any data failing these checks is rejected before factor execution.

## Schema Requirements

### Required Columns

| Column | Type | Constraints |
|--------|------|-------------|
| `date` | datetime | Parseable by `pd.to_datetime` |
| `symbol` | string | Any string identifier |
| `open` | float | Numeric, typically > 0 |
| `high` | float | Numeric, typically > 0 |
| `low` | float | Numeric, typically > 0 |
| `close` | float | Numeric, **strictly > 0** |
| `volume` | numeric | Numeric, **>= 0** |

### Optional Columns

| Column | Type | Use |
|--------|------|-----|
| `amount` | float | Total traded value |
| `pct_change` | float | Daily percentage change |
| `is_st` | bool | Special treatment flag |
| `is_limit_up` | bool | Limit-up flag |
| `is_limit_down` | bool | Limit-down flag |
| `listed_days` | int | Days since IPO |
| `is_suspended` | bool | Trading suspension flag |
| `industry` | string | Industry classification |
| `market_cap` | float | Market capitalization |

## Validation Checks

### 1. Required Columns
Missing any required column → **REJECT** with list of missing columns.

### 2. Unexpected Columns
Extra columns beyond the allowed set → **WARN** (not rejected). These columns are ignored by the evaluator but may be useful for optional neutralization.

### 3. Duplicate Rows
Duplicate `(date, symbol)` pairs → **REJECT**.

This is common when merging data from multiple sources (e.g., daily price + dividend data). The merger must deduplicate before validation.

### 4. Date Parsing
All `date` values must be parseable by `pd.to_datetime(errors="raise")`. Unparseable dates → **REJECT**.

### 5. Symbol Parsing
All `symbol` values must be convertible to string. This is a lenient check; the main requirement is that symbols are hashable and usable as groupby keys.

### 6. Numeric Validation
- `open`, `high`, `low`, `close`, `volume` must be numeric (coercible by `pd.to_numeric`)
- Non-numeric values → **REJECT**
- `close` must be **> 0** (non-positive close prices → **REJECT**)
- `volume` must be **>= 0** (negative volumes → **REJECT**)

## Forward Return Leakage Prevention

After schema validation, forward returns are computed. A second check prevents leakage:

```python
def drop_unavailable_forward_returns(df, train_end, horizons):
    for h in horizons:
        df.loc[df["date"] > train_end - h_days, f"fwd_return_{h}d"] = pd.NA
```

This ensures that the evaluator cannot use forward returns from dates beyond the train boundary, even if the raw data contains them.

## Common Data Quality Issues in A-Share Data

| Issue | Cause | Mitigation |
|-------|-------|------------|
| Suspended stocks | Trading halt | `is_suspended` flag; drop or set volume=0 |
| ST stocks | Special treatment | `is_st` flag; consider excluding from universe |
| Limit-up/down | Price bounds | `is_limit_up`, `is_limit_down` flags; may bias returns |
| IPO days | Extreme volatility | `listed_days` filter; exclude first N days |
| Adjusted vs unadjusted prices | Splits, dividends | Use `adj_close` or `qfq` adjustment |
| Missing intraday data | Data vendor gaps | `volume=0` or `is_suspended=True` |
| Duplicate timestamps | Vendor data overlap | Deduplicate before validation |
| Negative volumes | Data errors | Reject or correct to 0 |
| Zero close prices | Delisted or bad data | Reject; delisted stocks should be handled separately |

## Audit Trail

The `SchemaValidationReport` captures:
- `is_valid`: bool
- `missing_required`: list of missing columns
- `unexpected_columns`: list of extra columns
- `duplicate_rows`: count
- `negative_close_count`: count
- `negative_volume_count`: count
- `date_parse_errors`: count
- `symbol_parse_errors`: count
- `numeric_parse_errors`: count
- `warnings`: list of warning strings
- `errors`: list of error strings

This report is included in the `TrainEvaluationReport` for traceability.

## CI / Synthetic Data

In CI environments, synthetic panel data is generated with:
- Known date ranges
- No duplicates
- Positive closes and volumes
- No missing required columns

This ensures tests are deterministic and do not depend on external data sources.

## Real Data Pipeline (Future)

For production use with real A-share data:
1. Download from vendor (e.g., AKShare, Tushare, iFinD)
2. Apply adjustments (qfq/bfq)
3. Handle suspensions, ST status, IPO filters
4. Deduplicate
5. Run `PanelSchemaValidator`
6. Fix or reject rows based on `SchemaValidationReport`
7. Save cleaned data to `data/ashare_daily.parquet` (git-ignored)
8. Never commit raw or cleaned data to version control

## References

- `src/cogalpha/data/panel_schema.py`
- `src/cogalpha/data/returns.py`
- `tests/test_panel_schema.py`
- `tests/test_returns.py`
- `docs/STAGE4_REAL_TRAIN_EVALUATOR.md`
