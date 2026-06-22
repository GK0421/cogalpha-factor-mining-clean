"""HoldoutEvaluator: evaluate frozen factor library on holdout period data.

Uses Stage 4 evaluation components but restricts to holdout period only.
Never modifies the frozen factor library.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd

from cogalpha.data.panel_schema import PanelSchemaValidator
from cogalpha.data.returns import compute_forward_returns
from cogalpha.evaluation.factor_executor import FactorExecutor
from cogalpha.holdout.holdout_metrics import compute_holdout_metrics
from cogalpha.holdout.holdout_contract import HoldoutContract
from cogalpha.holdout.frozen_factor_library import FrozenFactorLibrary


@dataclass
class HoldoutEvaluatorConfig:
    """Configuration for holdout evaluation."""
    forward_horizon: int = 5
    min_cross_section_size: int = 30
    quantile_count: int = 5
    winsorize_enabled: bool = True
    winsorize_lower: float = 0.01
    winsorize_upper: float = 0.99
    neutralization_enabled: bool = False


@dataclass
class HoldoutEvaluationResult:
    """Result of a single factor's holdout evaluation."""
    factor_id: str
    holdout_metrics: dict = field(default_factory=dict)
    status: str = "ok"
    error: str | None = None
    warnings: list[str] = field(default_factory=list)
    diagnostics: dict = field(default_factory=dict)
    evaluated_at: str | None = None

    def __post_init__(self):
        if self.evaluated_at is None:
            self.evaluated_at = datetime.now(timezone.utc).isoformat()

    def is_valid(self) -> bool:
        return self.status == "ok" and self.error is None


class HoldoutEvaluator:
    """Evaluate a frozen factor library on holdout data only."""

    def __init__(
        self,
        panel_data: pd.DataFrame,
        contract: HoldoutContract,
        config: HoldoutEvaluatorConfig | None = None,
    ):
        self.config = config or HoldoutEvaluatorConfig()
        self.contract = contract
        self.executor = FactorExecutor()

        # Validate schema
        validator = PanelSchemaValidator()
        report = validator.validate(panel_data)
        if not report.is_valid:
            raise ValueError(f"Panel data schema invalid: {report.errors}")

        self.df = self._prepare_holdout_data(panel_data)

    def _prepare_holdout_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Filter to holdout period and compute forward returns."""
        df = df.copy()
        df["date"] = pd.to_datetime(df["date"])

        horizons = (self.config.forward_horizon,)
        df = compute_forward_returns(df, horizons=horizons)

        # Filter to holdout period only
        holdout_start_dt = pd.to_datetime(self.contract.holdout_start)
        holdout_end_dt = pd.to_datetime(self.contract.holdout_end)
        df = df[(df["date"] >= holdout_start_dt) & (df["date"] <= holdout_end_dt)]

        return df.reset_index(drop=True)

    def evaluate_one(self, factor: Any) -> HoldoutEvaluationResult:
        """Evaluate a single factor on holdout data."""
        factor_id = getattr(factor, "factor_id", "unknown")
        raw_code = getattr(factor, "raw_code", "") or getattr(factor, "expression", "")

        if not raw_code:
            return HoldoutEvaluationResult(
                factor_id=factor_id,
                status="error",
                error="No raw_code or expression provided",
            )

        # Execute factor
        factor_series = self.executor.execute(raw_code, self.df)
        if factor_series is None:
            return HoldoutEvaluationResult(
                factor_id=factor_id,
                status="error",
                error="Factor execution failed",
            )

        # Build daily evaluation DataFrame
        eval_df = self.df.copy()
        eval_df["factor"] = factor_series

        # Compute holdout metrics
        return_col = f"fwd_return_{self.config.forward_horizon}d"
        try:
            metrics = compute_holdout_metrics(
                eval_df,
                factor_col="factor",
                return_col=return_col,
                min_cross_section_size=self.config.min_cross_section_size,
                quantile_count=self.config.quantile_count,
                winsorize_enabled=self.config.winsorize_enabled,
                winsorize_lower=self.config.winsorize_lower,
                winsorize_upper=self.config.winsorize_upper,
                neutralization_enabled=self.config.neutralization_enabled,
            )
        except Exception as e:
            return HoldoutEvaluationResult(
                factor_id=factor_id,
                status="error",
                error=str(e),
            )

        return HoldoutEvaluationResult(
            factor_id=factor_id,
            holdout_metrics=metrics,
            status="ok",
            diagnostics={
                "forward_horizon": self.config.forward_horizon,
                "min_cross_section_size": self.config.min_cross_section_size,
                "quantile_count": self.config.quantile_count,
                "holdout_period": f"{self.contract.holdout_start} to {self.contract.holdout_end}",
                "forbidden_inputs": ["fwd_return", "train_metrics", "test_metrics", "holdout_metrics", "rank_score"],
            },
        )

    def evaluate_batch(self, library: FrozenFactorLibrary) -> list[HoldoutEvaluationResult]:
        """Evaluate all factors in a frozen library."""
        results = []
        for factor in library:
            try:
                result = self.evaluate_one(factor)
            except Exception as e:
                result = HoldoutEvaluationResult(
                    factor_id=getattr(factor, "factor_id", "unknown"),
                    status="error",
                    error=str(e),
                )
            results.append(result)
        return results
