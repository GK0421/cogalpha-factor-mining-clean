"""Neutralization (optional, light-weight implementation).

Regresses factor on industry dummies and log(market_cap) to get residual factor.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def neutralize(
    daily_df: pd.DataFrame,
    factor_col: str = "factor",
    industry_col: str = "industry",
    market_cap_col: str = "market_cap",
) -> pd.DataFrame:
    """Return a copy of daily_df with a new 'factor_neutral' column.

    If industry or market_cap are missing, returns original factor with warning.
    """
    df = daily_df.copy()
    if industry_col not in df.columns or market_cap_col not in df.columns:
        df["factor_neutral"] = df[factor_col]
        return df

    # Build regression matrix: [industry dummies, log(market_cap)]
    df["log_cap"] = np.log(df[market_cap_col].replace(0, np.nan))

    # One-hot encode industry
    dummies = pd.get_dummies(df[industry_col], prefix="ind", drop_first=True)

    X = pd.concat([dummies, df["log_cap"]], axis=1).dropna()
    y = df.loc[X.index, factor_col]

    if len(X) < len(dummies.columns) + 2:
        df["factor_neutral"] = df[factor_col]
        return df

    # Solve via least squares
    X_arr = np.column_stack([np.ones(len(X)), X.values.astype(float)])
    y_arr = y.values.astype(float)
    try:
        beta = np.linalg.lstsq(X_arr, y_arr, rcond=None)[0]
        residual = y_arr - X_arr @ beta
        df.loc[X.index, "factor_neutral"] = residual
    except np.linalg.LinAlgError:
        df["factor_neutral"] = df[factor_col]

    return df
