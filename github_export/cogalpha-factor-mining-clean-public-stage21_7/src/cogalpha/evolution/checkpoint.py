"""Checkpoint manager for saving and resuming evolution runs."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cogalpha.evolution.evolution_result import EvolutionResult
from cogalpha.evolution.generation_report import GenerationRunResult


@dataclass
class ResumeState:
    """State for resuming an evolution run."""

    last_generation_id: int
    candidates_for_next_generation: list[Any] = field(default_factory=list)
    elite_pool_snapshot: list[Any] = field(default_factory=list)
    config_snapshot: dict[str, Any] = field(default_factory=dict)
    seed: int | None = None
    audit_summary: dict[str, Any] = field(default_factory=dict)


class CheckpointManager:
    """Save and load evolution checkpoints."""

    def __init__(self, output_dir: Path | str = "outputs/evolution"):
        self.output_dir = Path(output_dir)

    def save_generation(self, run_id: str, generation_id: int, result: EvolutionResult) -> Path:
        """Save a single generation result."""
        run_dir = self.output_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        path = run_dir / f"generation_{generation_id:03d}.json"

        data = {
            "run_id": run_id,
            "generation_id": generation_id,
            "ranked_candidate_ids": [f.factor_id for f in result.ranked_candidates],
            "elite_factor_ids": [f.factor_id for f in result.elite_factors],
            "selected_parent_ids": [f.factor_id for f in result.selected_parents],
            "offspring_count": len(result.offspring_candidates),
            "offspring_ids": [o.factor_id for o in result.offspring_candidates],
            "generation_state": result.generation_state.to_dict(),
            "diagnostics": result.diagnostics,
            "offspring_diagnostics": result.offspring_diagnostics,
        }

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return path

    def load_generation(self, checkpoint_path: Path) -> dict[str, Any]:
        """Load a generation checkpoint."""
        with open(checkpoint_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_run_summary(self, run_result: GenerationRunResult, run_id: str) -> Path:
        """Save a run summary."""
        run_dir = self.output_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        path = run_dir / "run_summary.json"

        data = {
            "run_id": run_id,
            "generation_count": len(run_result.generations),
            "final_elite_count": len(run_result.final_elite),
            "best_factor_id": getattr(run_result.best_factor, "factor_id", None) if run_result.best_factor else None,
            "best_train_metrics": run_result.best_train_metrics,
            "run_diagnostics": run_result.run_diagnostics,
            "audit_trail_count": len(run_result.audit_trail),
            "config_snapshot": run_result.config_snapshot,
        }

        # Redact any potential secrets
        data = self._redact(data)

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return path

    def load_run_summary(self, path: Path) -> dict[str, Any]:
        """Load a run summary."""
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_resume_state(self, resume_state: ResumeState, run_id: str) -> Path:
        """Save resume state."""
        run_dir = self.output_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        path = run_dir / "resume_state.json"

        data = {
            "last_generation_id": resume_state.last_generation_id,
            "candidate_ids": [getattr(c, "factor_id", str(i)) for i, c in enumerate(resume_state.candidates_for_next_generation)],
            "elite_ids": [getattr(e, "factor_id", str(i)) for i, e in enumerate(resume_state.elite_pool_snapshot)],
            "config_snapshot": resume_state.config_snapshot,
            "seed": resume_state.seed,
            "audit_summary": resume_state.audit_summary,
        }

        data = self._redact(data)

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return path

    def load_resume_state(self, run_id: str) -> ResumeState | None:
        """Load resume state if it exists."""
        path = self.output_dir / run_id / "resume_state.json"
        if not path.exists():
            return None
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return ResumeState(
            last_generation_id=data.get("last_generation_id", 0),
            config_snapshot=data.get("config_snapshot", {}),
            seed=data.get("seed"),
            audit_summary=data.get("audit_summary", {}),
        )

    @staticmethod
    def _redact(obj: Any) -> Any:
        """Recursively redact api_key fields."""
        if isinstance(obj, dict):
            return {k: "***REDACTED***" if "api_key" in k.lower() else CheckpointManager._redact(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [CheckpointManager._redact(item) for item in obj]
        return obj
