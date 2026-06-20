"""Tests for holdout metrics.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from cogalpha.holdout.holdout_metrics import compute_holdout_metrics, _validate_holdout_metrics, FORBIDDEN_KEYS


class TestComputeHoldoutMetrics:
    def test_all_keys_have_holdout_prefix(self):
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
        metrics = compute_holdout_metrics(df, "factor", "fwd_return_5d")
        for key in metrics:
            assert key.startswith("holdout_"), f"Key {key} lacks holdout_ prefix"

    def test_no_train_metrics_in_output(self):
        dates = pd.date_range("2020-01-01", periods=10, freq="B")
        rows = []
        for date in dates:
            for i in range(50):
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": 1.0,
                    "fwd_return_5d": 1.0,
                })
        df = pd.DataFrame(rows)
        metrics = compute_holdout_metrics(df, "factor", "fwd_return_5d")
        for key in metrics:
            assert not key.startswith("train_"), f"Found train_ key: {key}"

    def test_no_test_metrics_in_output(self):
        dates = pd.date_range("2020-01-01", periods=10, freq="B")
        rows = []
        for date in dates:
            for i in range(50):
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": 1.0,
                    "fwd_return_5d": 1.0,
                })
        df = pd.DataFrame(rows)
        metrics = compute_holdout_metrics(df, "factor", "fwd_return_5d")
        for key in metrics:
            assert not key.startswith("test_"), f"Found test_ key: {key}"

    def test_no_oos_metrics_in_output(self):
        dates = pd.date_range("2020-01-01", periods=10, freq="B")
        rows = []
        for date in dates:
            for i in range(50):
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": 1.0,
                    "fwd_return_5d": 1.0,
                })
        df = pd.DataFrame(rows)
        metrics = compute_holdout_metrics(df, "factor", "fwd_return_5d")
        for key in metrics:
            assert not key.startswith("oos_"), f"Found oos_ key: {key}"

    def test_no_rank_score_in_output(self):
        dates = pd.date_range("2020-01-01", periods=10, freq="B")
        rows = []
        for date in dates:
            for i in range(50):
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": 1.0,
                    "fwd_return_5d": 1.0,
                })
        df = pd.DataFrame(rows)
        metrics = compute_holdout_metrics(df, "factor", "fwd_return_5d")
        assert "rank_score" not in metrics

    def test_random_factor_ic_near_zero(self):
        np.random.seed(42)
        dates = pd.date_range("2020-01-01", periods=20, freq="B")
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
        metrics = compute_holdout_metrics(df, "factor", "fwd_return_5d")
        mean_ic = metrics.get("holdout_mean_ic")
        if mean_ic is not None:
            assert abs(mean_ic) < 0.3, f"Random factor IC too large: {mean_ic}"

    def test_known_direction_factor(self):
        np.random.seed(42)
        dates = pd.date_range("2020-01-01", periods=20, freq="B")
        rows = []
        for date in dates:
            for i in range(50):
                f = i / 50.0
                r = f * 2.0 + np.random.randn() * 0.1
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": f,
                    "fwd_return_5d": r,
                })
        df = pd.DataFrame(rows)
        metrics = compute_holdout_metrics(df, "factor", "fwd_return_5d")
        assert metrics["holdout_mean_ic"] is not None
        assert metrics["holdout_mean_ic"] > 0.5

    def test_pairwise_dropna(self):
        dates = pd.date_range("2020-01-01", periods=5, freq="B")
        rows = []
        for date in dates:
            for i in range(10):
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": np.nan if i == 0 else 1.0,
                    "fwd_return_5d": np.nan if i == 1 else 1.0,
                })
        df = pd.DataFrame(rows)
        metrics = compute_holdout_metrics(df, "factor", "fwd_return_5d")
        assert metrics["holdout_valid_observations"] < 50

    def test_min_cross_section_size_skips(self):
        dates = pd.date_range("2020-01-01", periods=5, freq="B")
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
        metrics = compute_holdout_metrics(df, "factor", "fwd_return_5d", min_cross_section_size=30)
        assert metrics["holdout_valid_days"] == 0 or metrics["holdout_mean_ic"] is None

    def test_group_return_long_short(self):
        np.random.seed(42)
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
        metrics = compute_holdout_metrics(df, "factor", "fwd_return_5d")
        assert metrics["holdout_long_short_mean"] is not None
        assert metrics["holdout_long_short_mean"] > 0.5

    def test_turnover_computable(self):
        np.random.seed(42)
        dates = pd.date_range("2020-01-01", periods=10, freq="B")
        rows = []
        for date in dates:
            for i in range(20):
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": np.random.randn(),
                    "fwd_return_5d": np.random.randn(),
                })
        df = pd.DataFrame(rows)
        metrics = compute_holdout_metrics(df, "factor", "fwd_return_5d")
        assert metrics["holdout_mean_turnover"] is not None
        assert 0 <= metrics["holdout_mean_turnover"] <= 1

    def test_all_metric_keys_start_with_holdout(self):
        dates = pd.date_range("2020-01-01", periods=10, freq="B")
        rows = []
        for date in dates:
            for i in range(50):
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": 1.0,
                    "fwd_return_5d": 1.0,
                })
        df = pd.DataFrame(rows)
        metrics = compute_holdout_metrics(df, "factor", "fwd_return_5d")
        for key in metrics:
            assert key.startswith("holdout_") or key in ("status", "error", "warning", "diagnostics", "count"), f"Unexpected key: {key}"

    def test_empty_df_returns_none_metrics(self):
        df = pd.DataFrame({"date": [], "symbol": [], "factor": [], "fwd_return_5d": []})
        metrics = compute_holdout_metrics(df, "factor", "fwd_return_5d")
        assert metrics["holdout_mean_ic"] is None
        assert metrics["holdout_valid_days"] == 0

    def test_required_fields_present(self):
        dates = pd.date_range("2020-01-01", periods=10, freq="B")
        rows = []
        for date in dates:
            for i in range(50):
                rows.append({
                    "date": date,
                    "symbol": f"S{i:04d}",
                    "factor": 1.0,
                    "fwd_return_5d": 1.0,
                })
        df = pd.DataFrame(rows)
        metrics = compute_holdout_metrics(df, "factor", "fwd_return_5d")
        required = [
            "holdout_mean_ic", "holdout_icir", "holdout_mean_rank_ic", "holdout_rank_icir",
            "holdout_positive_ic_ratio", "holdout_long_short_mean", "holdout_long_short_t_stat",
            "holdout_monotonicity_score", "holdout_coverage", "holdout_missing_rate",
            "holdout_mean_turnover", "holdout_valid_days", "holdout_valid_observations",
        ]
        for key in required:
            assert key in metrics, f"Missing required key: {key}"
