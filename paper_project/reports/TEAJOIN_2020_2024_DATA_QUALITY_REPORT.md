# TEAJOIN 2020-2024 Data Quality Report

> **Run ID**: teajoin_full_2020_2024_20260621_1142
> **Date**: 2026-06-21T03:56:43Z

---

## Data Coverage

| Metric | Value | Status |
|--------|-------|--------|
| Total rows | 1,272,413 | [OK] |
| Unique symbols | 5,433 | [OK] |
| Date min | 2024-01-02 00:00:00 | — |
| Date max | 2024-12-31 00:00:00 | — |
| Columns | 23 | — |
| Full 2020-2024 coverage | No | [WARN] IN PROGRESS |

---

## Missing Data Analysis

| column                |   missing_count |   missing_pct |
|:----------------------|----------------:|--------------:|
| basic_pe              |          258508 |         20.32 |
| basic_pb              |           12628 |          0.99 |
| basic_ps              |            6090 |          0.48 |
| basic_volume_ratio    |            5864 |          0.46 |
| basic_close           |            5368 |          0.42 |
| basic_turnover_rate   |            5368 |          0.42 |
| basic_turnover_rate_f |            5368 |          0.42 |
| basic_total_share     |            5368 |          0.42 |
| basic_float_share     |            5368 |          0.42 |
| basic_free_share      |            5368 |          0.42 |
| basic_total_mv        |            5368 |          0.42 |
| basic_circ_mv         |            5368 |          0.42 |

---

## Validation Results

- **Invalid OHLC records**: 0
- **Zero-volume records**: 0
- **Duplicate key pairs**: 0

---

## Comparison with 2024-Only Data

The 2024-only dataset (Teajoin Tushare-compatible) was previously validated with the following characteristics:
- 1,272,413 firm-days
- 5,433 unique symbols
- 0 duplicate keys
- 0 invalid OHLC records
- ~20% missing PE (expected for loss-making stocks)

The 2020-2024 extension aims to replicate this quality standard across an additional 4 years of history. As of this report, the extension is in progress and validation will be updated upon completion.

---

*End of Data Quality Report*