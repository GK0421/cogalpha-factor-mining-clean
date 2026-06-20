"""Universe builder for CogAlpha factor mining.

Builds a uniform panel (same symbols on all dates) from a filtered
MultiIndex DataFrame."""

from __future__ import annotations

import pandas as pd


class UniverseBuilder:
    """Construct a tradable universe panel from OHLCV data.

    Handles cases where some symbols have fewer dates than others by
    forward-filling and adding a ``_is_filled`` flag column.
    """

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        if not isinstance(self.df.index, pd.MultiIndex):
            if {"date", "symbol"}.issubset(self.df.columns):
                self.df = self.df.set_index(["date", "symbol"]).sort_index()
            else:
                raise ValueError(
                    "DataFrame must have a (date, symbol) MultiIndex or "
                    "contain 'date' and 'symbol' columns."
                )

    def get_tradable_dates(self) -> pd.DatetimeIndex:
        """Return all unique dates in the DataFrame."""
        return pd.DatetimeIndex(self.df.index.get_level_values("date").unique())

    def get_symbols(self) -> list[str]:
        """Return all unique symbols in the DataFrame."""
        return self.df.index.get_level_values("symbol").unique().tolist()

    def get_tradable_universe(self, date: str) -> list[str]:
        """Return symbols that are tradable on ``date``.

        Tradable means: not ST, not newly listed, not suspended.
        """
        dt = pd.to_datetime(date)
        if dt not in self.df.index.get_level_values("date"):
            return []
        day_df = self.df.xs(dt, level="date")
        mask = pd.Series(True, index=day_df.index)
        if "is_st" in day_df.columns:
            mask &= ~day_df["is_st"].astype(bool)
        if "listed_days" in day_df.columns:
            mask &= day_df["listed_days"] >= 252
        if "is_limit_up" in day_df.columns:
            mask &= ~day_df["is_limit_up"].astype(bool)
        if "is_limit_down" in day_df.columns:
            mask &= ~day_df["is_limit_down"].astype(bool)
        if "volume" in day_df.columns:
            mask &= day_df["volume"] != 0
        if "close" in day_df.columns:
            mask &= day_df["close"].notna()
        return day_df.loc[mask].index.tolist()

    def build_panel(self) -> pd.DataFrame:
        """Build a uniform panel with the same symbols on every date.

        Missing observations are forward-filled per symbol and marked with
        a ``_is_filled`` boolean column.
        """
        dates = self.get_tradable_dates()
        symbols = self.get_symbols()

        # Create a full Cartesian index
        full_index = pd.MultiIndex.from_product(
            [dates, symbols], names=["date", "symbol"]
        )

        # Reindex to the full panel; introduces NaNs for missing combinations
        panel = self.df.reindex(full_index)

        # Forward-fill per symbol
        panel = panel.groupby(level="symbol").ffill()

        # Add a flag for filled rows (where the original data was missing)
        panel["_is_filled"] = False
        # After reindex, any row that was NaN in the numeric columns before
        # ffill is considered "filled". We use volume as a proxy for existence.
        original_index_set = set(self.df.index)
        panel["_is_filled"] = [
            idx not in original_index_set for idx in panel.index
        ]

        # Drop rows that are still NaN at the very start of each symbol
        panel = panel.groupby(level="symbol").apply(
            lambda g: g.dropna(subset=[c for c in g.columns if c != "_is_filled"])
        )
        # groupby.apply with a MultiIndex can add an extra level; clean it up
        if panel.index.nlevels > 2:
            panel = panel.droplevel(0)

        return panel.sort_index()
