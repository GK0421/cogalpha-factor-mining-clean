"""Tests for cross-sectional metrics (IC, RankIC, ICIR)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from cogalpha.evaluation.cross_sectional_metrics import (
    compute_ic,
    compute_rank_ic,
    compute_cross_sectional_metrics,
    winsorize_series,
)


class TestWinsorizeSeries:
    def test_basic_winsorization(self):
        s = pd.Series([1, 2, 3, 4, 100])
        result = winsorize_series(s, 0.2, 0.8)
        assert result.max() < 100
        assert result.min() > 1

    def test_no_change_within_limits(self):
        s = pd.Series([1, 2, 3, 4, 5])
        result = winsorize_series(s, 0.0, 1.0)
        assert (result == s).all()


class TestComputeIC:
    def test_perfect_positive_correlation(self):
        f = pd.Series([1, 2, 3, 4, 5])
        r = pd.Series([1, 2, 3, 4, 5])
        ic = compute_ic(f, r)
        assert ic > 0.99

    def test_perfect_negative_correlation(self):
        f = pd.Series([1, 2, 3, 4, 5])
        r = pd.Series([5, 4, 3, 2, 1])
        ic = compute_ic(f, r)
        assert ic < -0.99

    def test_no_correlation(self):
        np.random.seed(42)
        f = pd.Series(np.random.randn(100))
        r = pd.Series(np.random.randn(100))
        ic = compute_ic(f, r)
        assert abs(ic) < 0.5

    def test_too_few_observations(self):
        f = pd.Series([1, 2])
        r = pd.Series([1, 2])
        ic = compute_ic(f, r)
        assert np.isnan(ic)

    def test_with_nan(self):
        f = pd.Series([1, 2, np.nan, 4, 5])
        r = pd.Series([1, 2, 3, 4, 5])
        ic = compute_ic(f, r)
        assert not np.isnan(ic)


class TestComputeRankIC:
    def test_perfect_positive_rank_correlation(self):
        f = pd.Series([1, 2, 3, 4, 5])
        r = pd.Series([10, 20, 30, 40, 50])
        ric = compute_rank_ic(f, r)
        assert ric > 0.99

    def test_perfect_negative_rank_correlation(self):
        f = pd.Series([1, 2, 3, 4, 5])
        r = pd.Series([50, 40, 30, 20, 10])
        ric = compute_rank_ic(f, r)
        assert ric < -0.99


class TestComputeCrossSectionalMetrics:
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
        metrics = compute_cross_sectional_metrics(df, "factor", "fwd_return_5d", min_cross_section_size=30)
        assert "mean_ic" in metrics
        assert "icir" in metrics
        assert "mean_rank_ic" in metrics
        assert "rank_icir" in metrics
        assert "valid_days" in metrics
        assert metrics["valid_days"] == 10

    def test_insufficient_cross_section(self):
        dates = pd.date_range("2020-01-01", periods=5, freq="B")
        rows = []
        for date in dates:
            for i in range(5):  # less than min_cross_section_size
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": 1.0,
                    "fwd_return_5d": 1.0,
                })
        df = pd.DataFrame(rows)
        metrics = compute_cross_sectional_metrics(df, "factor", "fwd_return_5d", min_cross_section_size=30)
        assert np.isnan(metrics["mean_ic"])
        assert metrics["valid_days"] == 0

    def test_missing_columns_raises(self):
        df = pd.DataFrame({"date": [1, 2], "symbol": ["A", "B"]})
        with pytest.raises(ValueError, match="Missing columns"):
            compute_cross_sectional_metrics(df, "factor", "fwd_return_5d")

    def test_known_correlation_positive_ic(self):
        """If factor is positively correlated with return, mean_ic should be positive."""
        np.random.seed(42)
        dates = pd.date_range("2020-01-01", periods=20, freq="B")
        rows = []
        for date in dates:
            for i in range(50):
                f = np.random.randn()
                r = f * 0.5 + np.random.randn() * 0.3
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": f,
                    "fwd_return_5d": r,
                })
        df = pd.DataFrame(rows)
        metrics = compute_cross_sectional_metrics(df, "factor", "fwd_return_5d", min_cross_section_size=30)
        assert metrics["mean_ic"] > 0.3
        assert metrics["positive_ic_ratio"] > 0.5

    def test_winsorize_limits(self):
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
        metrics = compute_cross_sectional_metrics(df, "factor", "fwd_return_5d", winsorize_limits=(0.01, 0.99))
        assert "mean_ic" in metrics
        assert not np.isnan(metrics["mean_ic"])
