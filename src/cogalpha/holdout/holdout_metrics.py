"""Holdout metrics computation.

Reuses Stage 4 evaluation logic but prefixes all output keys with holdout_.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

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


FORBIDDEN_PREFIXES = ("train_", "test_", "oos_", "selection_", "fitness_")
FORBIDDEN_KEYS = {"rank_score", "test_metrics", "oos_score", "selection_score", "fitness_score"}


def _prefix_holdout(name: str) -> str:
    """Prefix a metric name with holdout_ if not already."""
    if name.startswith("holdout_"):
        return name
    return f"holdout_{name}"


def _validate_holdout_metrics(metrics: dict) -> None:
    """Ensure no forbidden keys are present."""
    for key in metrics:
        if key in FORBIDDEN_KEYS:
            raise ValueError(f"Forbidden key in holdout metrics: {key}")
        for prefix in FORBIDDEN_PREFIXES:
            if key.startswith(prefix) and key not in ("holdout_train_period", "holdout_test_period"):
                raise ValueError(f"Forbidden prefix in holdout metrics: {key}")


def compute_holdout_metrics(
    daily_df: pd.DataFrame,
    factor_col: str = "factor",
    return_col: str = "fwd_return_5d",
    min_cross_section_size: int = 30,
    quantile_count: int = 5,
    winsorize_enabled: bool = True,
    winsorize_lower: float = 0.01,
    winsorize_upper: float = 0.99,
    neutralization_enabled: bool = False,
    industry_col: str = "industry",
    market_cap_col: str = "market_cap",
) -> dict:
    """Compute all holdout metrics for a single factor.

    Returns dict with all keys prefixed by holdout_.
    """
    if daily_df.empty:
        return {
            "holdout_mean_ic": None,
            "holdout_icir": None,
            "holdout_mean_rank_ic": None,
            "holdout_rank_icir": None,
            "holdout_positive_ic_ratio": None,
            "holdout_t_stat": None,
            "holdout_long_short_mean": None,
            "holdout_long_short_t_stat": None,
            "holdout_monotonicity_score": None,
            "holdout_coverage": None,
            "holdout_missing_rate": None,
            "holdout_mean_turnover": None,
            "holdout_factor_std": None,
            "holdout_factor_unique_ratio": None,
            "holdout_valid_days": 0,
            "holdout_valid_observations": 0,
        }

    eval_df = daily_df.copy()
    eval_df[factor_col] = eval_df[factor_col].replace([np.inf, -np.inf], np.nan)

    # Winsorize
    if winsorize_enabled and factor_col in eval_df.columns:
        eval_df[factor_col] = winsorize(
            eval_df[factor_col], winsorize_lower, winsorize_upper
        )

    # Neutralize
    if neutralization_enabled:
        eval_df = neutralize(eval_df, factor_col, industry_col, market_cap_col)
        if "factor_neutral" in eval_df.columns:
            eval_df[factor_col] = eval_df["factor_neutral"]

    # Drop rows with missing factor or return
    eval_df = eval_df.dropna(subset=[factor_col, return_col])
    if eval_df.empty:
        return {
            "holdout_mean_ic": None,
            "holdout_icir": None,
            "holdout_mean_rank_ic": None,
            "holdout_rank_icir": None,
            "holdout_positive_ic_ratio": None,
            "holdout_t_stat": None,
            "holdout_long_short_mean": None,
            "holdout_long_short_t_stat": None,
            "holdout_monotonicity_score": None,
            "holdout_coverage": 0.0,
            "holdout_missing_rate": 1.0,
            "holdout_mean_turnover": None,
            "holdout_factor_std": None,
            "holdout_factor_unique_ratio": None,
            "holdout_valid_days": 0,
            "holdout_valid_observations": 0,
        }

    # Cross-sectional metrics
    winsorize_limits = (winsorize_lower, winsorize_upper) if winsorize_enabled else None
    cs = compute_cross_sectional_metrics(
        eval_df, factor_col, return_col, min_cross_section_size, winsorize_limits
    )

    # Group returns
    group = compute_group_returns(
        eval_df, factor_col, return_col, quantile_count
    )

    # Coverage / turnover
    coverage = compute_coverage(eval_df, factor_col)
    missing_rate = compute_missing_rate(eval_df, factor_col)
    turnover = compute_turnover_estimate(eval_df, factor_col)
    factor_std = compute_factor_std(eval_df, factor_col)
    factor_unique = compute_factor_unique_ratio(eval_df, factor_col)

    valid_days = cs.get("valid_days", 0)
    valid_obs = len(eval_df)

    metrics = {
        "holdout_mean_ic": cs.get("mean_ic"),
        "holdout_icir": cs.get("icir"),
        "holdout_mean_rank_ic": cs.get("mean_rank_ic"),
        "holdout_rank_icir": cs.get("rank_icir"),
        "holdout_positive_ic_ratio": cs.get("positive_ic_ratio"),
        "holdout_t_stat": cs.get("t_stat"),
        "holdout_long_short_mean": group.get("long_short_mean"),
        "holdout_long_short_t_stat": group.get("long_short_t_stat"),
        "holdout_monotonicity_score": group.get("monotonicity_score"),
        "holdout_coverage": coverage,
        "holdout_missing_rate": missing_rate,
        "holdout_mean_turnover": turnover,
        "holdout_factor_std": factor_std,
        "holdout_factor_unique_ratio": factor_unique,
        "holdout_valid_days": valid_days,
        "holdout_valid_observations": valid_obs,
    }

    # Round NaNs for cleaner output
    metrics = {k: (round(v, 6) if v is not None and not (isinstance(v, float) and np.isnan(v)) else None) for k, v in metrics.items()}

    _validate_holdout_metrics(metrics)
    return metrics
