"""Candidate update utilities for applying evaluation results."""

from __future__ import annotations

import copy
from typing import Any

from cogalpha.evaluation.evaluation_result import EvaluationResult


def apply_evaluation_result(
    candidate: Any,
    result: EvaluationResult,
    *,
    copy_candidate: bool = True,
) -> Any:
    """Apply evaluation result to a candidate.

    Only writes train_metrics, evaluation_status, evaluation_error, evaluation_diagnostics.
    Clears test_metrics if present.
    """
    target = copy.copy(candidate) if copy_candidate else candidate

    # Write train metrics
    target.train_metrics = dict(result.train_metrics)

    # Write evaluation metadata
    target.evaluation_status = result.status
    target.evaluation_error = result.error
    target.evaluation_diagnostics = dict(result.diagnostics)

    # Clear test_metrics
    target.test_metrics = {}

    return target


def apply_evaluation_results(
    candidates: list[Any],
    results: list[EvaluationResult],
    *,
    copy_candidate: bool = True,
) -> list[Any]:
    """Apply evaluation results to a list of candidates."""
    if len(candidates) != len(results):
        raise ValueError(f"Candidate count {len(candidates)} != result count {len(results)}")

    updated = []
    for cand, res in zip(candidates, results):
        updated.append(apply_evaluation_result(cand, res, copy_candidate=copy_candidate))
    return updated
