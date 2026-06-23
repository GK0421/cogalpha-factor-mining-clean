"""Tests for data filters."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from cogalpha.data.filters import DataFilter


def _make_synthetic_df() -> pd.DataFrame:
    """Build a small DataFrame with all required columns."""
    dates = pd.date_range("2023-01-01", periods=5, freq="B")
    symbols = ["A", "B"]
    records = []
    for sym in symbols:
        for i, d in enumerate(dates):
            records.append({
                "date": d,
                "symbol": sym,
                "open": 10.0 + i,
                "high": 11.0 + i,
                "low": 9.0 + i,
                "close": 10.5 + i,
                "volume": 1000 + i * 100,
                "amount": 10500.0 + i * 1000,
                "is_st": sym == "B" and i == 1,
                "is_limit_up": sym == "A" and i == 2,
                "is_limit_down": sym == "B" and i == 3,
                "listed_days": i + 1,
            })
    df = pd.DataFrame.from_records(records)
    df.set_index(["date", "symbol"], inplace=True)
    df.sort_index(inplace=True)
    return df


def test_remove_st():
    df = _make_synthetic_df()
    filt = DataFilter(df)
    result = filt.remove_st()
    # Row B @ 2023-01-03 (i=1) is ST
    assert len(result) == len(df) - 1
    assert not ((result.index.get_level_values("symbol") == "B") &
                (result.index.get_level_values("date") == pd.Timestamp("2023-01-03"))).any()


def test_remove_new_listing():
    df = _make_synthetic_df()
    filt = DataFilter(df)
    result = filt.remove_new_listing(min_days=3)
    # listed_days = 1,2,3,4,5 -> keep >=3 -> drop 1,2 (2 rows per symbol)
    assert len(result) == len(df) - 4
    assert (result["listed_days"] >= 3).all()


def test_remove_limit_up_down():
    df = _make_synthetic_df()
    filt = DataFilter(df)
    result = filt.remove_limit_up_down(optional=True)
    # A @ 2023-01-04 (i=2) is limit_up; B @ 2023-01-05 (i=3) is limit_down
    assert len(result) == len(df) - 2


def test_remove_limit_up_down_optional_false():
    df = _make_synthetic_df()
    filt = DataFilter(df)
    result = filt.remove_limit_up_down(optional=False)
    # Should pass through unchanged
    assert len(result) == len(df)


def test_remove_suspended():
    df = _make_synthetic_df().copy()
    # Set volume=0 for one row and NaN close for another
    df.loc[(pd.Timestamp("2023-01-03"), "A"), "volume"] = 0
    df.loc[(pd.Timestamp("2023-01-04"), "B"), "close"] = np.nan
    filt = DataFilter(df)
    result = filt.remove_suspended()
    assert len(result) == len(df) - 2
    assert (result["volume"] != 0).all()
    assert result["close"].notna().all()


def test_fill_missing():
    df = _make_synthetic_df().copy()
    # Introduce a NaN in the middle of a symbol group
    df.loc[(pd.Timestamp("2023-01-03"), "A"), "close"] = np.nan
    filt = DataFilter(df)
    result = filt.fill_missing()
    assert result["close"].isna().sum() == 0
    # The NaN should have been forward-filled from 2023-01-02 A
    filled_val = df.loc[(pd.Timestamp("2023-01-02"), "A"), "close"]
    assert result.loc[(pd.Timestamp("2023-01-03"), "A"), "close"] == filled_val


def test_fill_missing_drops_leading_nan():
    df = _make_synthetic_df().copy()
    # NaN at the very start of group A
    df.loc[(pd.Timestamp("2023-01-02"), "A"), "close"] = np.nan
    filt = DataFilter(df)
    result = filt.fill_missing()
    # Row with no prior value to fill from should be dropped
    assert (pd.Timestamp("2023-01-02"), "A") not in result.index


def test_missing_report():
    df = _make_synthetic_df().copy()
    df.loc[(pd.Timestamp("2023-01-03"), "A"), "close"] = np.nan
    filt = DataFilter(df)
    filt.fill_missing()
    report = filt.missing_report()
    assert "before" in report
    assert "after" in report
    assert report["before"]["close"] > 0.0
    assert report["after"]["close"] == 0.0


def test_apply_all():
    df = _make_synthetic_df()
    filt = DataFilter(df)
    result = filt.apply_all()
    # Should have removed ST, new listings (<252), limit up/down, and filled
    assert len(result) < len(df)
    assert result["close"].notna().all()


def test_apply_all_with_no_status_columns():
    """Graceful handling when synthetic data lacks status columns."""
    df = _make_synthetic_df()
    df = df.drop(columns=["is_st", "is_limit_up", "is_limit_down", "listed_days"])
    filt = DataFilter(df)
    result = filt.apply_all()
    # Only remove_suspended + fill_missing should run
    assert len(result) == len(df)  # no NaNs, no zeros in this data
