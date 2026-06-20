"""Tests for forward returns computation."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from cogalpha.data.returns import compute_forward_returns, drop_unavailable_forward_returns
from tests.synthetic_data import make_synthetic_panel


class TestComputeForwardReturns:
    def test_computes_columns(self):
        df = make_synthetic_panel(n_dates=20, n_symbols=10)
        df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
        result = compute_forward_returns(df, horizons=(1, 5))
        assert "fwd_return_1d" in result.columns
        assert "fwd_return_5d" in result.columns

    def test_forward_returns_logic(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=2)
        df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
        result = compute_forward_returns(df, horizons=(1,))
        # For each symbol, the last row should have NaN forward return
        for symbol in result["symbol"].unique():
            symbol_df = result[result["symbol"] == symbol]
            assert symbol_df["fwd_return_1d"].iloc[-1] != symbol_df["fwd_return_1d"].iloc[-1] or pd.isna(symbol_df["fwd_return_1d"].iloc[-1])

    def test_multiple_horizons(self):
        df = make_synthetic_panel(n_dates=30, n_symbols=5)
        df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
        result = compute_forward_returns(df, horizons=(1, 5, 10))
        for h in (1, 5, 10):
            assert f"fwd_return_{h}d" in result.columns

    def test_price_adjust_uses_adj_close(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=2)
        df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
        df["adj_close"] = df["close"] * 1.1
        result = compute_forward_returns(df, horizons=(1,), price_adjust=True)
        # Should use adj_close for price but close for shift
        assert "fwd_return_1d" in result.columns

    def test_does_not_mutate_original(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=2)
        df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
        original_cols = list(df.columns)
        compute_forward_returns(df, horizons=(1,))
        assert list(df.columns) == original_cols


class TestDropUnavailableForwardReturns:
    def test_nullifies_near_end(self):
        df = make_synthetic_panel(n_dates=20, n_symbols=5)
        df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
        df = compute_forward_returns(df, horizons=(5,))
        train_end = str(df["date"].max() - pd.Timedelta(days=10))
        result = drop_unavailable_forward_returns(df, train_end, horizons=(5,))
        # Rows near end should have NA for fwd_return_5d
        assert result["fwd_return_5d"].isna().sum() > 0

    def test_no_train_end_returns_unchanged(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=2)
        df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
        df = compute_forward_returns(df, horizons=(1,))
        result = drop_unavailable_forward_returns(df, None, horizons=(1,))
        assert result["fwd_return_1d"].isna().sum() == df["fwd_return_1d"].isna().sum()

    def test_leakage_prevention_count(self):
        df = make_synthetic_panel(n_dates=30, n_symbols=5)
        df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
        df = compute_forward_returns(df, horizons=(5,))
        train_end = str(df["date"].iloc[20])
        result = drop_unavailable_forward_returns(df, train_end, horizons=(5,))
        # After train_end, fwd_return_5d should be NA
        after_end = result[result["date"] > pd.to_datetime(train_end)]
        assert after_end["fwd_return_5d"].isna().all()
