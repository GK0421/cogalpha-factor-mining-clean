"""Cross-sectional metrics computation (IC, RankIC, ICIR, etc.).

All metrics computed on the train period only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def winsorize_series(s: pd.Series, lower: float = 0.01, upper: float = 0.99) -> pd.Series:
    """Winsorize a Series at given quantiles."""
    q_low = s.quantile(lower)
    q_high = s.quantile(upper)
    return s.clip(lower=q_low, upper=q_high)


def compute_ic(
    factor: pd.Series,
    forward_return: pd.Series,
    winsorize_limits: tuple[float, float] | None = None,
) -> float:
    """Pearson correlation between factor and forward return."""
    if winsorize_limits is not None:
        factor = winsorize_series(factor, *winsorize_limits)
    df = pd.DataFrame({"f": factor, "r": forward_return}).dropna()
    if len(df) < 3:
        return np.nan
    return df["f"].corr(df["r"])


def compute_rank_ic(
    factor: pd.Series,
    forward_return: pd.Series,
    winsorize_limits: tuple[float, float] | None = None,
) -> float:
    """Spearman correlation between ranked factor and ranked forward return."""
    if winsorize_limits is not None:
        factor = winsorize_series(factor, *winsorize_limits)
    df = pd.DataFrame({"f": factor, "r": forward_return}).dropna()
    if len(df) < 3:
        return np.nan
    return df["f"].corr(df["r"], method="spearman")


def compute_cross_sectional_metrics(
    daily_df: pd.DataFrame,
    factor_col: str = "factor",
    return_col: str = "fwd_return_5d",
    min_cross_section_size: int = 30,
    winsorize_limits: tuple[float, float] | None = (0.01, 0.99),
) -> dict[str, float]:
    """Compute daily cross-sectional metrics across a panel.

    Args:
        daily_df: DataFrame with date, factor, forward_return columns.
        factor_col: Column name for factor values.
        return_col: Column name for forward returns.
        min_cross_section_size: Minimum stocks per day to compute IC.
        winsorize_limits: Optional (lower, upper) quantile for winsorization.

    Returns:
        Dict of aggregated metrics: mean_ic, icir, mean_rank_ic, rank_icir, etc.
    """
    required = {factor_col, return_col}
    if not required.issubset(daily_df.columns):
        missing = required - set(daily_df.columns)
        raise ValueError(f"Missing columns: {missing}")

    ics = []
    rank_ics = []
    for date, group in daily_df.groupby("date"):
        if len(group) < min_cross_section_size:
            continue
        f = group[factor_col]
        r = group[return_col]
        ic = compute_ic(f, r, winsorize_limits)
        ric = compute_rank_ic(f, r, winsorize_limits)
        if not np.isnan(ic):
            ics.append(ic)
        if not np.isnan(ric):
            rank_ics.append(ric)

    if not ics:
        return {
            "mean_ic": np.nan,
            "std_ic": np.nan,
            "icir": np.nan,
            "mean_rank_ic": np.nan,
            "std_rank_ic": np.nan,
            "rank_icir": np.nan,
            "positive_ic_ratio": np.nan,
            "t_stat": np.nan,
            "valid_days": 0,
        }

    mean_ic = np.mean(ics)
    std_ic = np.std(ics, ddof=1)
    icir = mean_ic / std_ic if std_ic > 0 else np.nan
    mean_rank_ic = np.mean(rank_ics) if rank_ics else np.nan
    std_rank_ic = np.std(rank_ics, ddof=1) if rank_ics else np.nan
    rank_icir = mean_rank_ic / std_rank_ic if std_rank_ic > 0 else np.nan
    positive_ic_ratio = np.mean([x > 0 for x in ics])
    t_stat = mean_ic / (std_ic / np.sqrt(len(ics))) if std_ic > 0 else np.nan

    return {
        "mean_ic": round(mean_ic, 6),
        "std_ic": round(std_ic, 6),
        "icir": round(icir, 6),
        "mean_rank_ic": round(mean_rank_ic, 6),
        "std_rank_ic": round(std_rank_ic, 6),
        "rank_icir": round(rank_icir, 6),
        "positive_ic_ratio": round(positive_ic_ratio, 6),
        "t_stat": round(t_stat, 6),
        "valid_days": len(ics),
    }
