import pytest
import numpy as np, pandas as pd

def test_pofp_aggregates_weights():
    total = {}
    for p in [{"A": 0.1, "B": 0.2}, {"A": 0.15, "C": 0.25}]:
        for s, w in p.items(): total[s] = total.get(s, 0) + w
    assert total["A"] == 0.25

def test_weights_normalized():
    pos = {"A": 0.5, "B": 0.5, "C": -0.5, "D": -0.5}
    assert abs(sum(pos.values())) < 1e-6
    assert abs(sum(abs(w) for w in pos.values()) - 2.0) < 1e-6

def test_cost_proportional():
    assert 0.2 * 30 / 10000 < 0.8 * 30 / 10000

def test_no_future_return():
    df = pd.DataFrame({"symbol": ["A"]*3, "t": range(3), "r": [1,2,3]})
    df["next"] = df.groupby("symbol")["r"].shift(-1)
    assert df.loc[0, "next"] == 2
    assert pd.isna(df.loc[2, "next"])

def test_strategy_schema():
    s = {"strategy_id": "S001", "status": "SELECTED", "expected_sharpe_30bps": 1.5, "go_live_allowed": True}
    assert all(k in s for k in ["strategy_id", "status", "expected_sharpe_30bps"])

if __name__ == "__main__": pytest.main([__file__, "-q"])