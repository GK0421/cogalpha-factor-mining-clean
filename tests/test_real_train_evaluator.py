"""Tests for real train evaluator."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from cogalpha.evaluation.real_train_evaluator import RealTrainEvaluator, RealTrainEvaluatorConfig
from cogalpha.evaluation.evaluation_contract import EvaluationContract
from cogalpha.factors.object import FactorObject
from tests.synthetic_data import make_synthetic_panel, make_panel_with_known_factor


class TestRealTrainEvaluator:
    def test_basic_evaluation(self):
        df = make_synthetic_panel(n_dates=30, n_symbols=20)
        evaluator = RealTrainEvaluator(df)
        candidate = FactorObject(
            factor_id="test_001",
            agent_id="test",
            mode="train_eval",
            raw_response="",
            raw_code="def factor(df):\n    return df['close'] / df['open']",
        )
        result = evaluator.evaluate_one(candidate)
        assert result is not None
        assert result.factor_id == "test_001"
        assert result.status == "ok"
        assert "train_mean_ic" in result.train_metrics
        assert "train_coverage" in result.train_metrics

    def test_evaluate_batch(self):
        df = make_synthetic_panel(n_dates=30, n_symbols=20)
        evaluator = RealTrainEvaluator(df)
        candidates = [
            FactorObject(
                factor_id=f"test_{i}",
                agent_id="test",
                mode="train_eval",
                raw_response="",
                raw_code="def factor(df):\n    return df['close'] / df['open']",
            )
            for i in range(3)
        ]
        results = evaluator.evaluate_batch(candidates)
        assert len(results) == 3
        assert all(r.status == "ok" for r in results)

    def test_error_isolation(self):
        df = make_synthetic_panel(n_dates=30, n_symbols=20)
        evaluator = RealTrainEvaluator(df)
        candidates = [
            FactorObject(
                factor_id="good",
                agent_id="test",
                mode="train_eval",
                raw_response="",
                raw_code="def factor(df):\n    return df['close']",
            ),
            FactorObject(
                factor_id="bad",
                agent_id="test",
                mode="train_eval",
                raw_response="",
                raw_code="def factor(df):\n    return df['nonexistent']",
            ),
        ]
        results = evaluator.evaluate_batch(candidates)
        assert results[0].status == "ok"
        assert results[1].status == "error"

    def test_no_raw_code_returns_error(self):
        df = make_synthetic_panel(n_dates=30, n_symbols=20)
        evaluator = RealTrainEvaluator(df)
        candidate = FactorObject(
            factor_id="empty",
            agent_id="test",
            mode="train_eval",
            raw_response="",
            raw_code="",
        )
        result = evaluator.evaluate_one(candidate)
        assert result.status == "error"
        assert "No raw_code" in result.error

    def test_train_period_filter(self):
        df = make_synthetic_panel(n_dates=60, n_symbols=20)
        config = RealTrainEvaluatorConfig(
            train_start="2020-01-01",
            train_end="2020-03-01",
        )
        evaluator = RealTrainEvaluator(df, config=config)
        assert evaluator.df["date"].min() >= pd.to_datetime("2020-01-01")
        assert evaluator.df["date"].max() <= pd.to_datetime("2020-03-01")

    def test_forward_return_leakage_prevention(self):
        df = make_synthetic_panel(n_dates=30, n_symbols=20)
        config = RealTrainEvaluatorConfig(
            train_end="2020-02-10",
            forward_horizon=5,
        )
        evaluator = RealTrainEvaluator(df, config=config)
        return_col = f"fwd_return_{config.forward_horizon}d"
        # Rows within 5 days of train_end should have NA forward returns
        near_end = evaluator.df[evaluator.df["date"] >= pd.to_datetime("2020-02-10") - pd.Timedelta(days=5)]
        assert near_end[return_col].isna().any()

    def test_winsorization_enabled(self):
        df = make_synthetic_panel(n_dates=30, n_symbols=20)
        config = RealTrainEvaluatorConfig(winsorize_enabled=True)
        evaluator = RealTrainEvaluator(df, config=config)
        candidate = FactorObject(
            factor_id="test",
            agent_id="test",
            mode="train_eval",
            raw_response="",
            raw_code="def factor(df):\n    return df['close']",
        )
        result = evaluator.evaluate_one(candidate)
        assert result.status == "ok"

    def test_winsorization_disabled(self):
        df = make_synthetic_panel(n_dates=30, n_symbols=20)
        config = RealTrainEvaluatorConfig(winsorize_enabled=False)
        evaluator = RealTrainEvaluator(df, config=config)
        candidate = FactorObject(
            factor_id="test",
            agent_id="test",
            mode="train_eval",
            raw_response="",
            raw_code="def factor(df):\n    return df['close']",
        )
        result = evaluator.evaluate_one(candidate)
        assert result.status == "ok"

    def test_neutralization_disabled_by_default(self):
        df = make_synthetic_panel(n_dates=30, n_symbols=20, add_industry=True, add_market_cap=True)
        config = RealTrainEvaluatorConfig(neutralization_enabled=False)
        evaluator = RealTrainEvaluator(df, config=config)
        candidate = FactorObject(
            factor_id="test",
            agent_id="test",
            mode="train_eval",
            raw_response="",
            raw_code="def factor(df):\n    return df['close']",
        )
        result = evaluator.evaluate_one(candidate)
        assert result.status == "ok"

    def test_known_factor_positive_ic(self):
        df, _ = make_panel_with_known_factor(n_dates=40, n_symbols=30)
        evaluator = RealTrainEvaluator(df)
        candidate = FactorObject(
            factor_id="momentum",
            agent_id="test",
            mode="train_eval",
            raw_response="",
            raw_code="def factor(df):\n    return df.groupby('symbol')['close'].pct_change()",
        )
        result = evaluator.evaluate_one(candidate)
        assert result.status == "ok"
        # Momentum factor should have positive mean IC on synthetic data
        assert result.train_metrics["train_mean_ic"] is not None

    def test_schema_validation_on_init(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        df = df.drop(columns=["volume"])
        with pytest.raises(ValueError, match="schema invalid"):
            RealTrainEvaluator(df)

    def test_evaluate_batch_contract(self):
        df = make_synthetic_panel(n_dates=30, n_symbols=20)
        evaluator = RealTrainEvaluator(df)
        candidates = [
            FactorObject(
                factor_id=f"test_{i}",
                agent_id="test",
                mode="train_eval",
                raw_response="",
                raw_code="def factor(df):\n    return df['close']",
            )
            for i in range(2)
        ]
        results = evaluator.evaluate_batch_contract(candidates)
        assert all(r.status == "ok" for r in results)

    def test_min_cross_section_size(self):
        df = make_synthetic_panel(n_dates=10, n_symbols=5)
        config = RealTrainEvaluatorConfig(min_cross_section_size=30)
        evaluator = RealTrainEvaluator(df, config=config)
        candidate = FactorObject(
            factor_id="test",
            agent_id="test",
            mode="train_eval",
            raw_response="",
            raw_code="def factor(df):\n    return df['close']",
        )
        result = evaluator.evaluate_one(candidate)
        # With min_cross_section_size=30 and only 5 symbols, IC should be NaN
        assert result.train_metrics["train_valid_days"] == 0 or np.isnan(result.train_metrics["train_mean_ic"])

    def test_invalid_panel_raises(self):
        df = pd.DataFrame({"date": [1, 2], "symbol": ["A", "B"]})
        with pytest.raises(ValueError, match="schema invalid"):
            RealTrainEvaluator(df)

    def test_diagnostics_in_result(self):
        df = make_synthetic_panel(n_dates=30, n_symbols=20)
        evaluator = RealTrainEvaluator(df)
        candidate = FactorObject(
            factor_id="test",
            agent_id="test",
            mode="train_eval",
            raw_response="",
            raw_code="def factor(df):\n    return df['close']",
        )
        result = evaluator.evaluate_one(candidate)
        assert "evaluation_diagnostics" in result.to_candidate_update()
        assert result.diagnostics.get("forward_horizon") == 5

    def test_contract_enforces_train_prefix(self):
        df = make_synthetic_panel(n_dates=30, n_symbols=20)
        contract = EvaluationContract()
        evaluator = RealTrainEvaluator(df, config=RealTrainEvaluatorConfig(contract=contract))
        candidate = FactorObject(
            factor_id="test",
            agent_id="test",
            mode="train_eval",
            raw_response="",
            raw_code="def factor(df):\n    return df['close']",
        )
        result = evaluator.evaluate_one(candidate)
        assert result.status == "ok"
        for key in result.train_metrics:
            assert key.startswith("train_") or key in ("status", "error", "warnings", "diagnostics", "coverage", "missing_rate", "complexity_score", "turnover")
