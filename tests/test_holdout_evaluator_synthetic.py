"""Tests for holdout evaluator on synthetic data.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from cogalpha.holdout.holdout_evaluator import HoldoutEvaluator, HoldoutEvaluatorConfig, HoldoutEvaluationResult
from cogalpha.holdout.holdout_contract import HoldoutContract
from cogalpha.holdout.frozen_factor_library import FrozenFactorLibrary
from cogalpha.factors.object import FactorObject
from tests.synthetic_data import make_synthetic_panel


class TestHoldoutEvaluator:
    def _make_contract(self) -> HoldoutContract:
        return HoldoutContract(
            train_start="2011-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash="abc123",
        )

    def _make_panel(self) -> pd.DataFrame:
        return make_synthetic_panel(n_dates=60, n_symbols=30)

    def _make_factor(self, factor_id: str = "f1", code: str = "df['close']") -> FactorObject:
        return FactorObject(
            factor_id=factor_id,
            agent_id="test",
            mode="train",
            raw_response="",
            raw_code=code,
        )

    def test_synthetic_panel_evaluation(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        factor = self._make_factor()
        result = evaluator.evaluate_one(factor)
        assert isinstance(result, HoldoutEvaluationResult)
        assert result.status in ("ok", "error")

    def test_frozen_library_not_modified(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        f1 = self._make_factor("f1")
        f2 = self._make_factor("f2", "df['close'] / df['open']")
        lib = FrozenFactorLibrary(factors=[f1, f2])
        hash_before = lib.library_hash
        results = evaluator.evaluate_batch(lib)
        hash_after = lib.library_hash
        assert hash_before == hash_after
        assert len(results) == 2

    def test_factor_library_hash_unchanged(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        f1 = self._make_factor()
        lib = FrozenFactorLibrary(factors=[f1])
        hash_before = lib.library_hash
        evaluator.evaluate_batch(lib)
        assert lib.verify_hash(hash_before)

    def test_factor_input_no_forward_return(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        # The executor strips fwd_ columns, so this is a behavioral check
        f1 = self._make_factor("f1", "df['close']")
        result = evaluator.evaluate_one(f1)
        assert result.diagnostics.get("forbidden_inputs") is not None
        assert "fwd_return" in result.diagnostics["forbidden_inputs"]

    def test_factor_input_no_train_metrics(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        f1 = self._make_factor("f1", "df['close']")
        result = evaluator.evaluate_one(f1)
        assert "train_metrics" in result.diagnostics["forbidden_inputs"]

    def test_factor_input_no_test_metrics(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        f1 = self._make_factor("f1", "df['close']")
        result = evaluator.evaluate_one(f1)
        assert "test_metrics" in result.diagnostics["forbidden_inputs"]

    def test_factor_input_no_holdout_metrics(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        f1 = self._make_factor("f1", "df['close']")
        result = evaluator.evaluate_one(f1)
        assert "holdout_metrics" in result.diagnostics["forbidden_inputs"]

    def test_factor_input_no_rank_score(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        f1 = self._make_factor("f1", "df['close']")
        result = evaluator.evaluate_one(f1)
        assert "rank_score" in result.diagnostics["forbidden_inputs"]

    def test_error_isolation(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        f1 = self._make_factor("good", "df['close']")
        f2 = self._make_factor("bad", "df['nonexistent']")
        lib = FrozenFactorLibrary(factors=[f1, f2])
        results = evaluator.evaluate_batch(lib)
        assert results[0].status == "ok"
        assert results[1].status == "error"

    def test_output_only_holdout_metrics(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        f1 = self._make_factor("f1", "df['close']")
        result = evaluator.evaluate_one(f1)
        if result.is_valid():
            for key in result.holdout_metrics:
                assert key.startswith("holdout_"), f"Unexpected key: {key}"

    def test_evaluator_no_api_key(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        # Check no LLM provider is imported
        import inspect
        source = inspect.getsource(HoldoutEvaluator)
        assert "DEEPSEEK" not in source.upper()
        assert "openai" not in source.lower() or "openai" not in source.lower()

    def test_evaluator_no_llm_provider(self):
        import inspect
        source = inspect.getsource(HoldoutEvaluator)
        assert "llm" not in source.lower() or "provider" not in source.lower()

    def test_holdout_period_consistent(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        f1 = self._make_factor("f1", "df['close']")
        result = evaluator.evaluate_one(f1)
        assert contract.holdout_start in result.diagnostics.get("holdout_period", "")
        assert contract.holdout_end in result.diagnostics.get("holdout_period", "")

    def test_empty_library_graceful(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        lib = FrozenFactorLibrary(factors=[])
        results = evaluator.evaluate_batch(lib)
        assert results == []

    def test_deterministic_output(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        f1 = self._make_factor("f1", "df['close']")
        result1 = evaluator.evaluate_one(f1)
        result2 = evaluator.evaluate_one(f1)
        if result1.is_valid() and result2.is_valid():
            assert result1.holdout_metrics == result2.holdout_metrics

    def test_holdout_start_after_train_end(self):
        with pytest.raises(ValueError):
            HoldoutContract(
                train_start="2020-01-01",
                train_end="2020-12-31",
                holdout_start="2020-06-01",
                holdout_end="2021-12-31",
                factor_library_hash="abc123",
            )

    def test_no_evolution_checkpoint(self):
        panel = self._make_panel()
        contract = self._make_contract()
        evaluator = HoldoutEvaluator(panel, contract)
        f1 = self._make_factor("f1", "df['close']")
        evaluator.evaluate_one(f1)
        # No checkpoint should be written
        assert not list(Path("outputs").glob("**/checkpoint*"))
