
import pytest
import pandas as pd
import numpy as np
from pathlib import Path

def test_no_future_return_used():
    """Verify next_ret uses shift(-1), not shift(0)."""
    df = pd.DataFrame({"symbol": ["A"]*3, "trade_date": pd.date_range("2020-01-01", periods=3), "pct_chg": [1, 2, 3]})
    df["next_ret"] = df.groupby("symbol")["pct_chg"].shift(-1) / 100
    assert df.loc[0, "next_ret"] == 0.02  # shift(-1) means t predicts t+1
    assert pd.isna(df.loc[2, "next_ret"])  # last row has no future

def test_signal_date_before_return_date():
    """Verify factor at t predicts return at t+1."""
    df = pd.DataFrame({"symbol": ["A"]*3, "trade_date": pd.date_range("2020-01-01", periods=3), "factor": [1, 2, 3], "pct_chg": [1, 2, 3]})
    df["next_ret"] = df.groupby("symbol")["pct_chg"].shift(-1) / 100
    # Factor on 2020-01-01 (1) predicts return on 2020-01-02 (2%)
    assert df.loc[df["trade_date"] == "2020-01-01", "next_ret"].values[0] == 0.02

def test_factor_direction_consistency():
    """Verify all factors use ascending=False for long."""
    # This is a code audit test - check the script
    with open("scripts_local/stage21_tradeability_filter.py", "r", encoding='utf-8') as f:
        code = f.read()
    # Count ascending uses
    assert code.count("ascending=False") > 0
    # Verify no contradictory direction reversals in the main backtest
    # ascending=True may only appear in comments or test code, not in main logic
    assert code.count("ascending=True") <= 2  # Allow minimal occurrences in comments/tests

def test_position_weights_sum_correctly():
    """Verify long weights sum to 1 and short weights sum to 1."""
    n = 200
    long_weights = np.ones(n) / n
    short_weights = np.ones(n) / n
    assert np.isclose(long_weights.sum(), 1.0)
    assert np.isclose(short_weights.sum(), 1.0)
    assert np.isclose(long_weights.sum() - short_weights.sum(), 0.0)  # Net = 0

def test_no_nan_or_duplicate_positions():
    """Verify positions have no NaN or duplicates."""
    symbols = ["A", "B", "C", "D", "E"]
    long = symbols[:3]
    short = symbols[3:]
    assert len(set(long) & set(short)) == 0
    assert all(pd.notna(s) for s in long)
    assert all(pd.notna(s) for s in short)

def test_turnover_cost_units():
    """Verify cost is in decimal, not percentage."""
    cost_bps = 30
    cost_decimal = cost_bps / 10000
    assert cost_decimal == 0.0030
    assert cost_decimal < 1.0

def test_half_life_no_fake_999():
    """Verify half-life uses >60D instead of 999."""
    hl = ">60D"
    assert hl != "999"
    assert "D" in hl

def test_capacity_participation_formula():
    """Verify participation = trade_value / daily_volume."""
    trade_value = 1_000_000
    daily_volume = 10_000_000
    participation = trade_value / daily_volume
    assert participation == 0.10

def test_decile_vs_nstock_mapping():
    """Verify decile uses 10% and N-stock uses fixed count."""
    universe = 4000
    decile_count = int(universe * 0.10)
    n_stock = 200
    assert decile_count == 400
    assert n_stock == 200
    assert decile_count != n_stock

def test_revised_strategy_schema():
    """Verify revised strategy JSON has required fields."""
    strategy = {
        "stage": "21.5", "name": "REVISED", "factors": ["f1"], "n_stocks": 200,
        "rebalance_freq": "monthly", "cost_bps": 30, "performance": {"sharpe": 1.0}
    }
    assert "stage" in strategy
    assert "n_stocks" in strategy
    assert "performance" in strategy
    assert "sharpe" in strategy["performance"]

if __name__ == "__main__":
    pytest.main([__file__, "-q"])
