"""Tests for winsorization."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from cogalpha.evaluation.winsorize import winsorize


class TestWinsorize:
    def test_basic_winsorization(self):
        s = pd.Series([1, 2, 3, 4, 100])
        result = winsorize(s, 0.2, 0.8)
        assert result.max() < 100
        assert result.min() > 1

    def test_no_extremes_no_change(self):
        s = pd.Series([1, 2, 3, 4, 5])
        result = winsorize(s, 0.0, 1.0)
        assert (result == s).all()

    def test_with_nan(self):
        s = pd.Series([1, 2, np.nan, 4, 100])
        result = winsorize(s, 0.2, 0.8)
        assert result.max() < 100
        assert pd.isna(result.iloc[2])

    def test_all_same_values(self):
        s = pd.Series([5, 5, 5, 5, 5])
        result = winsorize(s, 0.01, 0.99)
        assert (result == 5).all()

    def test_quantile_clipping(self):
        s = pd.Series(range(100))
        result = winsorize(s, 0.05, 0.95)
        assert result.min() == pytest.approx(4.95, abs=0.01)
        assert result.max() == pytest.approx(94.05, abs=0.01)
