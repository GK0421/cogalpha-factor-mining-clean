"""Test helpers for synthetic panel data generation."""
from __future__ import annotations

import numpy as np
import pandas as pd


def make_synthetic_panel(
    n_dates: int = 60,
    n_symbols: int = 50,
    seed: int = 42,
    start_date: str = "2020-01-01",
    add_industry: bool = False,
    add_market_cap: bool = False,
) -> pd.DataFrame:
    """Create a synthetic A-share panel DataFrame."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start_date, periods=n_dates, freq="B")
    symbols = [f"S{i:04d}" for i in range(n_symbols)]
    rows = []
    for date in dates:
        for symbol in symbols:
            close = 10 + rng.normal()
            row = {
                "date": date,
                "symbol": symbol,
                "open": close * 0.99,
                "high": close * 1.02,
                "low": close * 0.98,
                "close": close,
                "volume": int(1e6 + rng.integers(0, 1e6)),
            }
            if add_industry:
                row["industry"] = f"IND{rng.integers(0, 5)}"
            if add_market_cap:
                row["market_cap"] = 1e9 + rng.integers(0, 1e10)
            rows.append(row)
    return pd.DataFrame(rows)


def make_panel_with_known_factor(
    n_dates: int = 60,
    n_symbols: int = 50,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.Series]:
    """Create panel where close_{t+1} - close_t is positively correlated with close_t - close_{t-1}."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=n_dates, freq="B")
    symbols = [f"S{i:04d}" for i in range(n_symbols)]
    rows = []
    for date in dates:
        for symbol in symbols:
            # Momentum-like: today's close is slightly correlated with yesterday's return
            close = 10 + rng.normal()
            row = {
                "date": date,
                "symbol": symbol,
                "open": close * 0.99,
                "high": close * 1.02,
                "low": close * 0.98,
                "close": close,
                "volume": int(1e6 + rng.integers(0, 1e6)),
            }
            rows.append(row)
    df = pd.DataFrame(rows)
    # Sort by symbol then date for momentum calculation
    df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
    # Add a simple momentum factor: past 1-day return
    df["factor"] = df.groupby("symbol")["close"].pct_change()
    return df, df["factor"]
