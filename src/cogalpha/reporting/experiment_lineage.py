"""Experiment lineage tracking for reproducibility."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class LineageEntry:
    """Single entry in the experiment lineage."""
    stage: str
    run_id: str
    input_artifacts: list[str] = field(default_factory=list)
    output_artifacts: list[str] = field(default_factory=list)
    git_commit: str = ""
    decision_use: str = ""  # e.g., "train_only", "diagnostic", "not_used"
    allowed_downstream: list[str] = field(default_factory=list)
    forbidden_downstream: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    notes: str = ""

    def to_markdown(self) -> str:
        lines = [
            f"### {self.stage} ({self.run_id})",
            "",
            f"- **Timestamp**: {self.timestamp}",
            f"- **Git Commit**: {self.git_commit or 'N/A'}",
            f"- **Decision Use**: {self.decision_use}",
            "",
            "**Input Artifacts**:",
        ]
        for art in self.input_artifacts or ["N/A"]:
            lines.append(f"- {art}")
        lines.append("")
        lines.append("**Output Artifacts**:")
        for art in self.output_artifacts or ["N/A"]:
            lines.append(f"- {art}")
        lines.append("")
        if self.allowed_downstream:
            lines.append("**Allowed Downstream**:")
            for a in self.allowed_downstream:
                lines.append(f"- {a}")
            lines.append("")
        if self.forbidden_downstream:
            lines.append("**Forbidden Downstream**:")
            for f in self.forbidden_downstream:
                lines.append(f"- {f}")
            lines.append("")
        if self.notes:
            lines.append(f"**Notes**: {self.notes}")
            lines.append("")
        return "\n".join(lines)


@dataclass
class ExperimentLineage:
    """Collection of lineage entries tracking the full experiment pipeline."""
    entries: list[LineageEntry] = field(default_factory=list)
    run_id: str = ""
    title: str = "Experiment Lineage"

    def add(self, entry: LineageEntry) -> None:
        self.entries.append(entry)

    def to_markdown(self) -> str:
        lines = [
            f"# {self.title}",
            "",
            f"**Report Run ID**: {self.run_id or 'N/A'}",
            "",
            "## Summary",
            f"- Total stages documented: {len(self.entries)}",
            "",
            "## Stages",
            "",
        ]
        for entry in self.entries:
            lines.append(entry.to_markdown())
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("> **Note**: This lineage table documents the provenance of all artifacts. "
                     "It does not imply causality or performance guarantees. "
                     "This is not investment advice."
        )
        lines.append("")
        return "\n".join(lines)

    def save(self, path: str) -> None:
        from pathlib import Path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.to_markdown())
