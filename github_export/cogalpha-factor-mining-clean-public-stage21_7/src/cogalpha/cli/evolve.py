"""Public API for running train-only evolution."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cogalpha.evaluation.train_evaluator import MockTrainEvaluator
from cogalpha.evolution.audit_export import AuditExporter
from cogalpha.evolution.checkpoint import CheckpointManager
from cogalpha.evolution.generation_config import GenerationConfig
from cogalpha.evolution.generation_report import GenerationRunResult
from cogalpha.evolution.generation_runner import GenerationRunner


def run_train_only_evolution(
    initial_candidates: list[Any],
    train_data: Any = None,
    config: GenerationConfig | None = None,
    evaluator: Any | None = None,
    output_dir: Path | str | None = None,
    enable_checkpoint: bool = True,
) -> GenerationRunResult:
    """Run a train-only evolution.

    This is the minimal user-facing entry point.
    """
    cfg = config or GenerationConfig()
    eval_inst = evaluator or MockTrainEvaluator(seed=cfg.evaluation_seed or 42)
    ckpt = CheckpointManager(output_dir or "outputs/evolution") if enable_checkpoint else None

    runner = GenerationRunner(
        config=cfg,
        evaluator=eval_inst,
        checkpoint_manager=ckpt,
    )
    result = runner.run(initial_candidates, train_data)

    # Export if checkpoint enabled
    if ckpt:
        run_id = f"run_{cfg.seed or 0}"
        ckpt.save_run_summary(result, run_id)
        exporter = AuditExporter(output_dir or "outputs/evolution")
        exporter.export_all(result, run_id)

    return result
