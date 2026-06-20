"""Forward returns calculation for train-period evaluation.

Forward returns are used only as training labels inside the evaluator.
They are NEVER passed to factor functions as input.
"""
from __future__ import annotations

import pandas as pd


def compute_forward_returns(
    df: pd.DataFrame,
    horizons: tuple[int, ...] = (1, 5, 10, 20),
    close_col: str = "close",
    price_adjust: bool = True,
) -> pd.DataFrame:
    """Compute forward returns by symbol group.

    Args:
        df: Panel DataFrame with columns [date, symbol, close, ...]
        horizons: Forward return horizons in trading days.
        close_col: Column name for closing price.
        price_adjust: If True, use adjusted close if available.

    Returns:
        DataFrame with new columns fwd_return_1d, fwd_return_5d, etc.
    """
    df = df.copy()
    if price_adjust and "adj_close" in df.columns:
        price = df["adj_close"]
    else:
        price = df[close_col]

    # Group by symbol, shift forward to get future returns
    for h in horizons:
        # Use groupby transform to avoid index alignment issues
        fwd = df.groupby("symbol")[close_col].shift(-h)
        df[f"fwd_return_{h}d"] = (fwd / price - 1.0).where(price > 0)

    return df


def drop_unavailable_forward_returns(
    df: pd.DataFrame,
    train_end: str | None = None,
    horizons: tuple[int, ...] = (1, 5, 10, 20),
) -> pd.DataFrame:
    """Drop rows where forward returns would leak past train_end.

    If train_end is given, rows within horizon days before train_end
    are dropped for the given horizon columns.
    """
    if train_end is None:
        return df

    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    train_end_dt = pd.to_datetime(train_end)

    for h in horizons:
        col = f"fwd_return_{h}d"
        if col not in df.columns:
            continue
        # Drop rows where forward return would be computed past train_end
        mask = df["date"] <= (train_end_dt - pd.Timedelta(days=h))
        df.loc[~mask, col] = pd.NA

    return df
