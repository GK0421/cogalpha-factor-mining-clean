"""Tests for neutralization."""
from __future__ import annotations

import numpy as np
import pandas as pd

from cogalpha.evaluation.neutralization import neutralize


class TestNeutralization:
    def test_neutralize_with_industry_and_cap(self):
        df = pd.DataFrame({
            "factor": [1, 2, 3, 4, 5],
            "industry": ["A", "A", "B", "B", "B"],
            "market_cap": [1e9, 2e9, 3e9, 4e9, 5e9],
        })
        result = neutralize(df, "factor", "industry", "market_cap")
        assert "factor_neutral" in result.columns
        assert result["factor_neutral"].notna().sum() > 0

    def test_neutralize_missing_columns_returns_original(self):
        df = pd.DataFrame({
            "factor": [1, 2, 3, 4, 5],
        })
        result = neutralize(df, "factor", "industry", "market_cap")
        assert "factor_neutral" in result.columns
        assert (result["factor_neutral"] == df["factor"]).all()

    def test_neutralize_insufficient_data(self):
        df = pd.DataFrame({
            "factor": [1, 2],
            "industry": ["A", "B"],
            "market_cap": [1e9, 2e9],
        })
        result = neutralize(df, "factor", "industry", "market_cap")
        assert "factor_neutral" in result.columns

    def test_zero_cap_handling(self):
        df = pd.DataFrame({
            "factor": [1, 2, 3, 4, 5],
            "industry": ["A", "A", "B", "B", "B"],
            "market_cap": [0, 2e9, 0, 4e9, 5e9],
        })
        result = neutralize(df, "factor", "industry", "market_cap")
        assert "factor_neutral" in result.columns
