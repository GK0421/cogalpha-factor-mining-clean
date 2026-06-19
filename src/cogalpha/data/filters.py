"""Data filters for CogAlpha factor mining.

Filters remove non-tradable or problematic rows from OHLCV data.
All filters operate on point-in-time information only (no forward-looking)."""

from __future__ import annotations

import pandas as pd


class DataFilter:
    """Filter OHLCV DataFrames to remove non-tradable observations.

    Expects a DataFrame with MultiIndex (date, symbol) and columns:
    open, high, low, close, volume, amount, is_st, is_limit_up,
    is_limit_down, listed_days.

    For synthetic data where status columns may not exist, filters
    gracefully skip or pass through.
    """

    def __init__(self, df: pd.DataFrame):
        self._original = df.copy()
        self.df = df.copy()

    # ------------------------------------------------------------------ #
    # Individual filters
    # ------------------------------------------------------------------ #

    def remove_st(self) -> pd.DataFrame:
        """Drop rows where the stock is ST (special treatment) on that day."""
        if "is_st" not in self.df.columns:
            return self.df
        self.df = self.df.loc[~self.df["is_st"].astype(bool)].copy()
        return self.df

    def remove_new_listing(self, min_days: int = 252) -> pd.DataFrame:
        """Drop rows where the stock has been listed fewer than ``min_days``."""
        if "listed_days" not in self.df.columns:
            return self.df
        self.df = self.df.loc[self.df["listed_days"] >= min_days].copy()
        return self.df

    def remove_limit_up_down(self, optional: bool = True) -> pd.DataFrame:
        """If ``optional=True``, drop rows where the stock hit limit-up or limit-down."""
        if not optional:
            return self.df
        has_limit_up = "is_limit_up" in self.df.columns
        has_limit_down = "is_limit_down" in self.df.columns
        if not has_limit_up and not has_limit_down:
            return self.df
        mask = pd.Series(True, index=self.df.index)
        if has_limit_up:
            mask &= ~self.df["is_limit_up"].astype(bool)
        if has_limit_down:
            mask &= ~self.df["is_limit_down"].astype(bool)
        self.df = self.df.loc[mask].copy()
        return self.df

    def remove_suspended(self) -> pd.DataFrame:
        """Drop rows where volume is zero or close is NaN (suspended trading)."""
        if "volume" in self.df.columns:
            self.df = self.df.loc[self.df["volume"] != 0].copy()
        if "close" in self.df.columns:
            self.df = self.df.loc[self.df["close"].notna()].copy()
        return self.df

    def fill_missing(self) -> pd.DataFrame:
        """Forward-fill missing values per symbol, then drop rows still NaN at start."""
        df = self.df.copy()
        if "symbol" in df.index.names:
            df = df.groupby(level="symbol").ffill()
        elif "symbol" in df.columns:
            df = df.groupby("symbol").ffill()
        else:
            df = df.ffill()
        self.df = df.dropna()
        return self.df

    def missing_report(self) -> dict:
        """Return missing-rate per column before and after filling."""
        before = self._original.isna().mean().to_dict()
        after = self.df.isna().mean().to_dict()
        return {
            "before": {k: round(float(v), 6) for k, v in before.items()},
            "after": {k: round(float(v), 6) for k, v in after.items()},
        }

    # ------------------------------------------------------------------ #
    # Chained filter
    # ------------------------------------------------------------------ #

    def apply_all(
        self,
        remove_st: bool = True,
        remove_new_listing: bool = True,
        remove_limit: bool = True,
        remove_suspended: bool = True,
    ) -> pd.DataFrame:
        """Apply all filters in a single chain."""
        if remove_st:
            self.remove_st()
        if remove_new_listing:
            self.remove_new_listing()
        if remove_limit:
            self.remove_limit_up_down(optional=True)
        if remove_suspended:
            self.remove_suspended()
        self.fill_missing()
        return self.df
