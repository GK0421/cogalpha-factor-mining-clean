"""Group return and long-short analysis.

Computes quantile-based group returns and top-minus-bottom spread.
All metrics are train-period only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def compute_group_returns(
    daily_df: pd.DataFrame,
    factor_col: str = "factor",
    return_col: str = "fwd_return_5d",
    quantile_count: int = 5,
    ascending: bool = False,
) -> dict[str, float]:
    """Compute quantile group returns and long-short spread.

    Args:
        daily_df: DataFrame with date, factor, forward_return.
        factor_col: Factor column name.
        return_col: Forward return column name.
        quantile_count: Number of quantile groups.
        ascending: If True, top quantile = lowest factor values.

    Returns:
        Dict with group_return_mean, long_short_mean, etc.
    """
    if quantile_count < 2:
        raise ValueError("quantile_count must be >= 2")

    daily_ls = []
    group_returns = {i: [] for i in range(1, quantile_count + 1)}

    for date, group in daily_df.groupby("date"):
        if len(group) < quantile_count * 2:
            continue

        # Drop rows with missing factor or return
        g = group[[factor_col, return_col]].dropna()
        if len(g) < quantile_count * 2:
            continue

        # Assign quantile labels (1 = bottom, quantile_count = top)
        try:
            g["q"] = pd.qcut(g[factor_col], q=quantile_count, labels=range(1, quantile_count + 1), duplicates="drop")
        except ValueError:
            continue
        g["q"] = g["q"].astype(int)

        # Group mean returns
        for q in range(1, quantile_count + 1):
            mean_ret = g.loc[g["q"] == q, return_col].mean()
            group_returns[q].append(mean_ret)

        # Long-short
        if ascending:
            long_q = 1
            short_q = quantile_count
        else:
            long_q = quantile_count
            short_q = 1

        long_ret = g.loc[g["q"] == long_q, return_col].mean()
        short_ret = g.loc[g["q"] == short_q, return_col].mean()
        if pd.notna(long_ret) and pd.notna(short_ret):
            daily_ls.append(long_ret - short_ret)

    if not daily_ls:
        return {
            "group_return_mean": {},
            "long_short_mean": np.nan,
            "long_short_t_stat": np.nan,
            "monotonicity_score": np.nan,
        }

    group_mean = {q: np.mean(rets) for q, rets in group_returns.items()}
    ls_mean = np.mean(daily_ls)
    ls_std = np.std(daily_ls, ddof=1)
    ls_t = ls_mean / (ls_std / np.sqrt(len(daily_ls))) if ls_std > 0 else np.nan

    # Monotonicity: correlation of quantile rank with group mean return
    ranks = list(range(1, quantile_count + 1))
    means = [group_mean[q] for q in ranks]
    if len(set(means)) > 1:
        mono = np.corrcoef(ranks, means)[0, 1]
    else:
        mono = np.nan

    return {
        "group_return_mean": {f"group_{q}": round(v, 6) for q, v in group_mean.items()},
        "long_short_mean": round(ls_mean, 6),
        "long_short_t_stat": round(ls_t, 6),
        "monotonicity_score": round(mono, 6),
    }
