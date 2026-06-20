"""Tests for group return and long-short analysis."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from cogalpha.evaluation.group_return import compute_group_returns


class TestComputeGroupReturns:
    def test_basic_computation(self):
        np.random.seed(42)
        dates = pd.date_range("2020-01-01", periods=10, freq="B")
        rows = []
        for date in dates:
            for i in range(50):
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": np.random.randn(),
                    "fwd_return_5d": np.random.randn(),
                })
        df = pd.DataFrame(rows)
        metrics = compute_group_returns(df, "factor", "fwd_return_5d", quantile_count=5)
        assert "group_return_mean" in metrics
        assert "long_short_mean" in metrics
        assert "long_short_t_stat" in metrics
        assert "monotonicity_score" in metrics
        assert len(metrics["group_return_mean"]) == 5

    def test_monotonicity_with_known_factor(self):
        """If factor perfectly predicts return, monotonicity should be high."""
        dates = pd.date_range("2020-01-01", periods=10, freq="B")
        rows = []
        for date in dates:
            for i in range(50):
                f = i / 50.0
                r = f * 2.0
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": f,
                    "fwd_return_5d": r,
                })
        df = pd.DataFrame(rows)
        metrics = compute_group_returns(df, "factor", "fwd_return_5d", quantile_count=5)
        assert metrics["monotonicity_score"] > 0.9
        assert metrics["long_short_mean"] > 0.5

    def test_insufficient_data_returns_nan(self):
        dates = pd.date_range("2020-01-01", periods=2, freq="B")
        rows = []
        for date in dates:
            for i in range(5):
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": 1.0,
                    "fwd_return_5d": 1.0,
                })
        df = pd.DataFrame(rows)
        metrics = compute_group_returns(df, "factor", "fwd_return_5d", quantile_count=5)
        assert np.isnan(metrics["long_short_mean"])

    def test_quantile_count_validation(self):
        df = pd.DataFrame({"date": [1], "symbol": ["A"], "factor": [1], "fwd_return_5d": [1]})
        with pytest.raises(ValueError, match="quantile_count must be >= 2"):
            compute_group_returns(df, "factor", "fwd_return_5d", quantile_count=1)

    def test_ascending_parameter(self):
        dates = pd.date_range("2020-01-01", periods=10, freq="B")
        rows = []
        for date in dates:
            for i in range(50):
                f = i / 50.0
                r = f * 2.0
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": f,
                    "fwd_return_5d": r,
                })
        df = pd.DataFrame(rows)
        metrics = compute_group_returns(df, "factor", "fwd_return_5d", quantile_count=5, ascending=True)
        # ascending=True means top quantile = lowest factor values, so long-short should be negative
        assert metrics["long_short_mean"] < 0
