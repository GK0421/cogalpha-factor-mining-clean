"""Tests for factor execution sandbox."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from cogalpha.evaluation.factor_executor import FactorExecutor, extract_function, FORBIDDEN_PATTERNS
from tests.synthetic_data import make_synthetic_panel


class TestFactorExecutor:
    def test_simple_expression(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        result = executor.execute("df['close']", df)
        assert result is not None
        assert len(result) == len(df)
        assert (result == df["close"]).all()

    def test_function_definition(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        code = "def factor(df):\n    return df['close'] / df['open']"
        result = executor.execute(code, df)
        assert result is not None
        assert len(result) == len(df)

    def test_forbidden_pattern_eval(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        result = executor.execute("eval('1+1')", df)
        assert result is None

    def test_forbidden_pattern_exec(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        result = executor.execute("exec('pass')", df)
        assert result is None

    def test_forbidden_pattern_open(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        result = executor.execute("open('file.txt')", df)
        assert result is None

    def test_forbidden_pattern_os(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        result = executor.execute("import os\nos.system('ls')", df)
        assert result is None

    def test_forbidden_pattern_importlib(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        result = executor.execute("__import__('os')", df)
        assert result is None

    def test_strip_prohibited_columns(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        df["fwd_return_5d"] = 1.0
        df["test_metric"] = 2.0
        df["holdout_score"] = 3.0
        executor = FactorExecutor()
        clean = executor._strip_prohibited_columns(df)
        assert "fwd_return_5d" not in clean.columns
        assert "test_metric" not in clean.columns
        assert "holdout_score" not in clean.columns
        assert "close" in clean.columns

    def test_strip_future_return(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        df["future_return"] = 1.0
        executor = FactorExecutor()
        clean = executor._strip_prohibited_columns(df)
        assert "future_return" not in clean.columns

    def test_returns_series(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        result = executor.execute("df['close'] * 2", df)
        assert isinstance(result, pd.Series)

    def test_returns_array_converted_to_series(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        code = "def factor(df):\n    return np.ones(len(df))"
        result = executor.execute(code, df)
        assert result is not None
        assert isinstance(result, pd.Series)

    def test_invalid_code_returns_none(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        result = executor.execute("invalid syntax here!!!", df)
        assert result is None

    def test_empty_code_returns_none(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        result = executor.execute("", df)
        assert result is None

    def test_rank_and_zscore_available(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        code = "def factor(df):\n    return rank(df['close'])"
        result = executor.execute(code, df)
        assert result is not None
        code2 = "def factor(df):\n    return zscore(df['close'])"
        result2 = executor.execute(code2, df)
        assert result2 is not None

    def test_allowed_math_functions(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        code = "def factor(df):\n    return log(df['close'])"
        result = executor.execute(code, df)
        assert result is not None

    def test_result_alignment_with_index(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        result = executor.execute("df['close']", df)
        assert len(result) == len(df)
        assert result.index.equals(df.index)

    def test_none_result_returns_none(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        code = "def factor(df):\n    return None"
        result = executor.execute(code, df)
        assert result is None

    def test_exception_in_function_returns_none(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        executor = FactorExecutor()
        code = "def factor(df):\n    return df['nonexistent_column']"
        result = executor.execute(code, df)
        assert result is None


class TestExtractFunction:
    def test_extracts_named_function(self):
        code = "def factor(df):\n    return df['close']"
        extracted = extract_function(code, "factor")
        assert "def factor" in extracted

    def test_wraps_expression(self):
        code = "df['close'] / df['open']"
        extracted = extract_function(code, "factor")
        assert "def factor" in extracted
        assert "return" in extracted

    def test_empty_returns_empty(self):
        assert extract_function("", "factor") == ""
