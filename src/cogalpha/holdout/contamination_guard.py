"""ContaminationGuard: prevents holdout metrics from leaking back into the evolution loop.

Checks that no holdout results are written to evolution artifacts, checkpoints,
rank scores, or any selection mechanism.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class ContaminationGuardResult:
    """Result of contamination check."""
    passed: bool
    violations: list[str] = field(default_factory=list)
    checked_paths: list[str] = field(default_factory=list)
    no_feedback_confirmed: bool = False
    library_hash_before: str = ""
    library_hash_after: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "violations": self.violations,
            "checked_paths": self.checked_paths,
            "no_feedback_confirmed": self.no_feedback_confirmed,
            "library_hash_before": self.library_hash_before,
            "library_hash_after": self.library_hash_after,
            "timestamp": self.timestamp,
        }


class ContaminationGuard:
    """Guard against holdout contamination of the evolution loop."""

    def __init__(self, output_root: str = "outputs/holdout_audit"):
        self.output_root = Path(output_root)
        self.violations: list[str] = []

    def check(
        self,
        library_hash_before: str,
        library_hash_after: str,
        holdout_results: list,
        no_feedback: bool = True,
        output_path: str | None = None,
    ) -> ContaminationGuardResult:
        """Run all contamination checks."""
        self.violations = []
        checked_paths = []

        # 1. Library hash must not change
        if library_hash_before != library_hash_after:
            self.violations.append(
                f"Library hash changed: {library_hash_before} -> {library_hash_after}"
            )
        checked_paths.append("library_hash")

        # 2. No feedback must be enabled
        if not no_feedback:
            self.violations.append("no_feedback is False; holdout results may flow back to evolution")
        checked_paths.append("no_feedback")

        # 3. Check output path is in holdout audit directory
        if output_path is not None:
            out = Path(output_path)
            if not str(out).startswith(str(self.output_root)):
                self.violations.append(
                    f"Output path {out} is not under {self.output_root}"
                )
        checked_paths.append("output_path")

        # 4. Check results don't contain forbidden keys
        for result in holdout_results:
            metrics = getattr(result, "holdout_metrics", {}) or {}
            for key in metrics:
                if key.startswith("train_"):
                    self.violations.append(f"Holdout result contains train_ key: {key}")
                if key.startswith("test_"):
                    self.violations.append(f"Holdout result contains test_ key: {key}")
                if key in ("rank_score", "selection_score", "fitness_score"):
                    self.violations.append(f"Holdout result contains forbidden selection key: {key}")
        checked_paths.append("holdout_metrics_keys")

        # 5. Check no evolution checkpoints would be written
        evo_checkpoints = list(Path("outputs").glob("**/checkpoint*"))
        if evo_checkpoints:
            for cp in evo_checkpoints:
                if "holdout" not in str(cp):
                    self.violations.append(
                        f"Evolution checkpoint detected during holdout audit: {cp}"
                    )
        checked_paths.append("evolution_checkpoints")

        # 6. Check no elite pool writes
        elite_pool = list(Path("outputs").glob("**/elite_pool*"))
        if elite_pool:
            for ep in elite_pool:
                if "holdout" not in str(ep):
                    self.violations.append(
                        f"Elite pool artifact detected during holdout audit: {ep}"
                    )
        checked_paths.append("elite_pool")

        # 7. Check no parent selection writes
        parent_sel = list(Path("outputs").glob("**/parent*"))
        if parent_sel:
            for ps in parent_sel:
                if "holdout" not in str(ps):
                    self.violations.append(
                        f"Parent selection artifact detected during holdout audit: {ps}"
                    )
        checked_paths.append("parent_selection")

        passed = len(self.violations) == 0
        return ContaminationGuardResult(
            passed=passed,
            violations=self.violations,
            checked_paths=checked_paths,
            no_feedback_confirmed=no_feedback,
            library_hash_before=library_hash_before,
            library_hash_after=library_hash_after,
        )

    def check_library_unchanged(self, library, hash_before: str) -> bool:
        """Quick check if library hash is unchanged."""
        from cogalpha.holdout.frozen_factor_library import FrozenFactorLibrary
        if isinstance(library, FrozenFactorLibrary):
            return library.verify_hash(hash_before)
        return True
