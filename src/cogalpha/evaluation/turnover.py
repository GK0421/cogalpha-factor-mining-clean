"""Coverage, missing rate, and turnover estimation.

All metrics are computed on the train period only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def compute_coverage(
    daily_df: pd.DataFrame,
    factor_col: str = "factor",
) -> float:
    """Fraction of date-symbol pairs with non-null factor values."""
    total = len(daily_df)
    if total == 0:
        return 0.0
    valid = daily_df[factor_col].notna().sum()
    return round(valid / total, 6)


def compute_missing_rate(
    daily_df: pd.DataFrame,
    factor_col: str = "factor",
) -> float:
    """Fraction of date-symbol pairs with missing factor values."""
    total = len(daily_df)
    if total == 0:
        return 0.0
    missing = daily_df[factor_col].isna().sum()
    return round(missing / total, 6)


def compute_daily_coverage(
    daily_df: pd.DataFrame,
    factor_col: str = "factor",
) -> pd.Series:
    """Daily coverage ratio (valid factor / total stocks per day)."""
    total = daily_df.groupby("date").size()
    valid = daily_df.groupby("date")[factor_col].apply(lambda x: x.notna().sum())
    return (valid / total).fillna(0)


def compute_turnover_estimate(
    daily_df: pd.DataFrame,
    factor_col: str = "factor",
    top_quantile: float = 0.2,
) -> float:
    """Estimate turnover of top quantile portfolio.

    Turnover = 1 - intersection(prev_top, curr_top) / size(prev_top)
    """
    daily_top = {}
    for date, group in daily_df.groupby("date"):
        g = group[[factor_col, "symbol"]].dropna()
        if len(g) == 0:
            continue
        threshold = g[factor_col].quantile(1 - top_quantile)
        top_set = set(g.loc[g[factor_col] >= threshold, "symbol"])
        daily_top[date] = top_set

    dates = sorted(daily_top.keys())
    turnovers = []
    for i in range(1, len(dates)):
        prev = daily_top[dates[i - 1]]
        curr = daily_top[dates[i]]
        if len(prev) == 0:
            continue
        intersection = len(prev & curr)
        turnover = 1 - (intersection / len(prev))
        turnovers.append(turnover)

    if not turnovers:
        return np.nan
    return round(np.mean(turnovers), 6)


def compute_factor_std(
    daily_df: pd.DataFrame,
    factor_col: str = "factor",
) -> float:
    """Standard deviation of daily cross-sectional factor std."""
    stds = daily_df.groupby("date")[factor_col].std().dropna()
    if len(stds) == 0:
        return np.nan
    return round(stds.mean(), 6)


def compute_factor_unique_ratio(
    daily_df: pd.DataFrame,
    factor_col: str = "factor",
) -> float:
    """Ratio of unique factor values to total observations."""
    total = daily_df[factor_col].notna().sum()
    if total == 0:
        return 0.0
    unique = daily_df[factor_col].nunique()
    return round(unique / total, 6)
