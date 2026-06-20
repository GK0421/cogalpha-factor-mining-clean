"""Real A-share train evaluator.

Combines factor execution, cross-sectional metrics, group returns,
coverage, missing rate, and turnover estimation into a single
train-only evaluation pipeline.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd
import numpy as np

from cogalpha.data.panel_schema import PanelSchemaValidator
from cogalpha.data.returns import compute_forward_returns, drop_unavailable_forward_returns
from cogalpha.evaluation.factor_executor import FactorExecutor
from cogalpha.evaluation.evaluation_result import EvaluationResult
from cogalpha.evaluation.evaluation_contract import EvaluationContract
from cogalpha.evaluation.cross_sectional_metrics import compute_cross_sectional_metrics
from cogalpha.evaluation.group_return import compute_group_returns
from cogalpha.evaluation.turnover import (
    compute_coverage,
    compute_missing_rate,
    compute_turnover_estimate,
    compute_factor_std,
    compute_factor_unique_ratio,
)
from cogalpha.evaluation.winsorize import winsorize
from cogalpha.evaluation.neutralization import neutralize


@dataclass
class RealTrainEvaluatorConfig:
    """Configuration for real train evaluator."""
    train_start: str | None = None
    train_end: str | None = None
    forward_horizon: int = 5
    min_cross_section_size: int = 30
    quantile_count: int = 5
    winsorize_enabled: bool = True
    winsorize_lower: float = 0.01
    winsorize_upper: float = 0.99
    neutralization_enabled: bool = False
    contract: EvaluationContract = EvaluationContract()


class RealTrainEvaluator:
    """Evaluate factors on real A-share panel data."""

    def __init__(self, panel_data: pd.DataFrame, config: RealTrainEvaluatorConfig | None = None):
        self.config = config or RealTrainEvaluatorConfig()
        self.executor = FactorExecutor()
        self.contract = self.config.contract

        # Validate schema
        validator = PanelSchemaValidator()
        report = validator.validate(panel_data)
        if not report.is_valid:
            raise ValueError(f"Panel data schema invalid: {report.errors}")

        # Prepare data: compute forward returns, filter to train period
        self.df = self._prepare_data(panel_data)

    def _prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Prepare panel data: compute forward returns, filter train period."""
        df = df.copy()
        df["date"] = pd.to_datetime(df["date"])

        # Compute forward returns
        horizons = (self.config.forward_horizon,)
        df = compute_forward_returns(df, horizons=horizons)

        # Filter to train period
        if self.config.train_start:
            df = df[df["date"] >= pd.to_datetime(self.config.train_start)]
        if self.config.train_end:
            df = df[df["date"] <= pd.to_datetime(self.config.train_end)]
            # Drop rows where forward return would leak past train_end
            df = drop_unavailable_forward_returns(df, self.config.train_end, horizons)

        return df.reset_index(drop=True)

    def evaluate_one(self, candidate: Any) -> EvaluationResult:
        """Evaluate a single candidate."""
        self.contract.validate_candidate_input(candidate)
        sanitized = self.contract.sanitize_candidate(candidate)

        factor_id = getattr(sanitized, "factor_id", "unknown")
        raw_code = getattr(sanitized, "raw_code", "") or getattr(sanitized, "expression", "")

        if not raw_code:
            return EvaluationResult(
                factor_id=factor_id,
                status="error",
                error="No raw_code or expression provided",
                train_metrics={},
            )

        # Execute factor
        factor_series = self.executor.execute(raw_code, self.df)
        if factor_series is None:
            return EvaluationResult(
                factor_id=factor_id,
                status="error",
                error="Factor execution failed",
                train_metrics={},
            )

        # Build daily evaluation DataFrame
        eval_df = self.df.copy()
        eval_df["factor"] = factor_series

        # Drop rows with missing factor or return
        return_col = f"fwd_return_{self.config.forward_horizon}d"
        eval_df = eval_df.dropna(subset=["factor", return_col])

        if len(eval_df) == 0:
            return EvaluationResult(
                factor_id=factor_id,
                status="error",
                error="No valid factor-return pairs after dropping NA",
                train_metrics={},
            )

        # Winsorize
        if self.config.winsorize_enabled:
            eval_df["factor"] = winsorize(
                eval_df["factor"],
                self.config.winsorize_lower,
                self.config.winsorize_upper,
            )

        # Neutralize
        if self.config.neutralization_enabled:
            eval_df = neutralize(eval_df, factor_col="factor")
            eval_df["factor"] = eval_df["factor_neutral"]

        # Cross-sectional metrics
        cs_metrics = compute_cross_sectional_metrics(
            eval_df,
            factor_col="factor",
            return_col=return_col,
            min_cross_section_size=self.config.min_cross_section_size,
            winsorize_limits=(self.config.winsorize_lower, self.config.winsorize_upper) if self.config.winsorize_enabled else None,
        )

        # Group returns
        group_metrics = compute_group_returns(
            eval_df,
            factor_col="factor",
            return_col=return_col,
            quantile_count=self.config.quantile_count,
        )

        # Coverage / missing / turnover
        coverage = compute_coverage(eval_df, "factor")
        missing_rate = compute_missing_rate(eval_df, "factor")
        turnover = compute_turnover_estimate(eval_df, "factor")
        factor_std = compute_factor_std(eval_df, "factor")
        factor_unique = compute_factor_unique_ratio(eval_df, "factor")

        valid_days = cs_metrics.get("valid_days", 0)
        valid_obs = len(eval_df)

        train_metrics = {
            "train_mean_ic": cs_metrics.get("mean_ic", np.nan),
            "train_icir": cs_metrics.get("icir", np.nan),
            "train_mean_rank_ic": cs_metrics.get("mean_rank_ic", np.nan),
            "train_rank_icir": cs_metrics.get("rank_icir", np.nan),
            "train_positive_ic_ratio": cs_metrics.get("positive_ic_ratio", np.nan),
            "train_t_stat": cs_metrics.get("t_stat", np.nan),
            "train_long_short_mean": group_metrics.get("long_short_mean", np.nan),
            "train_long_short_t_stat": group_metrics.get("long_short_t_stat", np.nan),
            "train_monotonicity_score": group_metrics.get("monotonicity_score", np.nan),
            "train_coverage": coverage,
            "train_missing_rate": missing_rate,
            "train_turnover": turnover,
            "train_factor_std": factor_std,
            "train_factor_unique_ratio": factor_unique,
            "train_valid_days": valid_days,
            "train_valid_observations": valid_obs,
        }

        # Round NaNs for cleaner output
        train_metrics = {k: (round(v, 6) if not (isinstance(v, float) and np.isnan(v)) else None) for k, v in train_metrics.items()}

        # Validate output
        try:
            self.contract.validate_metrics_output(train_metrics)
        except ValueError as e:
            return EvaluationResult(
                factor_id=factor_id,
                status="error",
                error=f"Output contract violation: {e}",
                train_metrics=train_metrics,
            )

        return EvaluationResult(
            factor_id=factor_id,
            train_metrics=train_metrics,
            status="ok",
            diagnostics={
                "group_return_mean": group_metrics.get("group_return_mean", {}),
                "forward_horizon": self.config.forward_horizon,
                "min_cross_section_size": self.config.min_cross_section_size,
                "quantile_count": self.config.quantile_count,
                "ignored_fields": ["test_metrics", "fwd_return_columns_not_passed_to_factor"],
            },
        )

    def evaluate_batch(self, candidates: list[Any]) -> list[EvaluationResult]:
        """Evaluate a batch of candidates."""
        results = []
        for candidate in candidates:
            try:
                result = self.evaluate_one(candidate)
            except Exception as e:
                result = EvaluationResult(
                    factor_id=getattr(candidate, "factor_id", "unknown"),
                    status="error",
                    error=str(e),
                    train_metrics={},
                )
            results.append(result)
        return results

    def evaluate_batch_contract(self, candidates: list[Any]) -> list[EvaluationResult]:
        """Evaluate batch with full contract enforcement."""
        results = self.evaluate_batch(candidates)
        for r in results:
            try:
                self.contract.validate_metrics_output(r.train_metrics)
            except ValueError as e:
                r.status = "error"
                r.error = f"Contract violation: {e}"
        return results
