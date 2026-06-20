"""Schema tests for AKShare loader."""

from __future__ import annotations

import pandas as pd
import pytest

from cogalpha.data.akshare_loader import fetch_sample_data, _ensure_akshare


def _akshare_available() -> bool:
    try:
        _ensure_akshare()
        return True
    except ImportError:
        return False


REQUIRED_COLUMNS = {
    "open",
    "high",
    "low",
    "close",
    "volume",
    "amount",
    "pct_change",
    "is_st",
    "is_limit_up",
    "is_limit_down",
    "listed_days",
}


def _skip_if_akshare_unavailable():
    if not _akshare_available():
        pytest.skip("AKShare not available in this environment")


def _skip_on_network_error(func):
    """Decorator that skips the test when a network error occurs."""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except (RuntimeError, ConnectionError, OSError) as exc:
            if any(kw in str(exc).lower() for kw in ("network", "proxy", "connection", "timeout")):
                pytest.skip("AKShare not available in this environment")
            raise
    return wrapper


@_skip_on_network_error
def test_fetch_sample_data_schema():
    _skip_if_akshare_unavailable()
    df = fetch_sample_data(n_symbols=2, days=30)
    assert isinstance(df, pd.DataFrame)
    assert isinstance(df.index, pd.MultiIndex)
    assert set(df.index.names) == {"date", "symbol"}
    assert REQUIRED_COLUMNS.issubset(df.columns)
    assert df.index.get_level_values("date").dtype == "datetime64[ns]"
    assert df["open"].dtype in (float, "float64")
    assert df["close"].dtype in (float, "float64")
    assert df["volume"].dtype in (int, "int64", "float64")
    assert df["is_st"].dtype == bool or set(df["is_st"].unique()).issubset({True, False})
    assert df["is_limit_up"].dtype == bool or set(df["is_limit_up"].unique()).issubset({True, False})
    assert df["is_limit_down"].dtype == bool or set(df["is_limit_down"].unique()).issubset({True, False})
    assert df["listed_days"].dtype in (int, "int64")


@_skip_on_network_error
def test_fetch_sample_data_non_empty():
    _skip_if_akshare_unavailable()
    df = fetch_sample_data(n_symbols=2, days=30)
    assert len(df) > 0
    assert df.index.get_level_values("symbol").nunique() <= 2


def test_akshare_import_error_message():
    """If AKShare is not installed, the import path should raise with our message."""
    if _akshare_available():
        pytest.skip("AKShare is available in this environment")
    with pytest.raises(ImportError) as exc_info:
        _ensure_akshare()
    assert "AKShare not available" in str(exc_info.value)
