"""Tests for coverage, missing rate, and turnover."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from cogalpha.evaluation.turnover import (
    compute_coverage,
    compute_missing_rate,
    compute_daily_coverage,
    compute_turnover_estimate,
    compute_factor_std,
    compute_factor_unique_ratio,
)


class TestCoverage:
    def test_full_coverage(self):
        df = pd.DataFrame({"factor": [1, 2, 3, 4, 5]})
        assert compute_coverage(df, "factor") == 1.0

    def test_partial_coverage(self):
        df = pd.DataFrame({"factor": [1, np.nan, 3, np.nan, 5]})
        assert compute_coverage(df, "factor") == 0.6

    def test_empty_dataframe(self):
        df = pd.DataFrame({"factor": []})
        assert compute_coverage(df, "factor") == 0.0


class TestMissingRate:
    def test_no_missing(self):
        df = pd.DataFrame({"factor": [1, 2, 3]})
        assert compute_missing_rate(df, "factor") == 0.0

    def test_some_missing(self):
        df = pd.DataFrame({"factor": [1, np.nan, 3]})
        assert compute_missing_rate(df, "factor") == pytest.approx(1/3, abs=0.01)


class TestDailyCoverage:
    def test_computes_by_date(self):
        df = pd.DataFrame({
            "date": ["2020-01-01", "2020-01-01", "2020-01-02", "2020-01-02"],
            "factor": [1, np.nan, 1, 2],
        })
        dc = compute_daily_coverage(df, "factor")
        assert len(dc) == 2
        assert dc.iloc[0] == 0.5
        assert dc.iloc[1] == 1.0


class TestTurnoverEstimate:
    def test_zero_turnover_for_constant_portfolio(self):
        dates = pd.date_range("2020-01-01", periods=5, freq="B")
        rows = []
        for date in dates:
            for i in range(10):
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": i,  # constant ranking
                })
        df = pd.DataFrame(rows)
        turnover = compute_turnover_estimate(df, "factor", top_quantile=0.2)
        # Same top stocks every day, turnover should be ~0
        assert turnover == pytest.approx(0.0, abs=0.01)

    def test_high_turnover_for_random_portfolio(self):
        np.random.seed(42)
        dates = pd.date_range("2020-01-01", periods=10, freq="B")
        rows = []
        for date in dates:
            for i in range(20):
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": np.random.randn(),
                })
        df = pd.DataFrame(rows)
        turnover = compute_turnover_estimate(df, "factor", top_quantile=0.2)
        assert turnover > 0.3

    def test_single_date_returns_nan(self):
        df = pd.DataFrame({
            "date": ["2020-01-01"],
            "symbol": ["S0001"],
            "factor": [1.0],
        })
        turnover = compute_turnover_estimate(df, "factor")
        assert np.isnan(turnover)


class TestFactorStd:
    def test_computes_std(self):
        df = pd.DataFrame({
            "date": ["2020-01-01", "2020-01-01", "2020-01-02", "2020-01-02"],
            "factor": [1, 2, 3, 4],
        })
        std = compute_factor_std(df, "factor")
        assert std > 0

    def test_empty_returns_nan(self):
        df = pd.DataFrame({"date": [], "factor": []})
        std = compute_factor_std(df, "factor")
        assert np.isnan(std)


class TestFactorUniqueRatio:
    def test_all_unique(self):
        df = pd.DataFrame({"factor": [1, 2, 3, 4, 5]})
        assert compute_factor_unique_ratio(df, "factor") == 1.0

    def test_all_same(self):
        df = pd.DataFrame({"factor": [1, 1, 1, 1, 1]})
        assert compute_factor_unique_ratio(df, "factor") == 0.2

    def test_with_nan(self):
        df = pd.DataFrame({"factor": [1, 2, np.nan, 2, 1]})
        ratio = compute_factor_unique_ratio(df, "factor")
        assert 0 < ratio < 1
