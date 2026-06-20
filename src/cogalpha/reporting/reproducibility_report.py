"""Reproducibility report documenting environment, seeds, and rerun instructions."""
from __future__ import annotations

from dataclasses import dataclass, field
import sys
import platform
from typing import Any


@dataclass
class ReproducibilityReport:
    """Reproducibility information for independent replication."""

    git_commit: str = ""
    python_version: str = field(default_factory=lambda: sys.version)
    platform: str = field(default_factory=lambda: platform.platform())
    seeds: dict = field(default_factory=dict)
    package_versions: dict = field(default_factory=dict)
    artifact_hashes: dict = field(default_factory=dict)
    rerun_instructions: list[str] = field(default_factory=list)
    notes: str = ""

    def __post_init__(self):
        if not self.seeds:
            self.seeds = {
                "numpy": "Not set — set before running for deterministic results.",
                "random": "Not set — set before running for deterministic results.",
                "pandas": "Not set — set before running for deterministic results.",
            }
        if not self.rerun_instructions:
            self.rerun_instructions = [
                "1. Clone the repository and checkout the git commit listed above.",
                "2. Install dependencies from requirements.txt.",
                "3. Set random seeds to the values listed above.",
                "4. Run the full pipeline with the same configuration YAML.",
                "5. Verify artifact hashes match the values listed above.",
                "6. Run holdout audit independently and compare contamination guard results.",
            ]
        if not self.package_versions:
            try:
                import numpy
                import pandas
                self.package_versions = {
                    "numpy": numpy.__version__,
                    "pandas": pandas.__version__,
                }
            except Exception:
                self.package_versions = {"numpy": "unknown", "pandas": "unknown"}

    def to_markdown(self) -> str:
        lines = [
            "# Reproducibility Report",
            "",
            f"- **Git Commit**: {self.git_commit or 'N/A'}",
            f"- **Python Version**: {self.python_version}",
            f"- **Platform**: {self.platform}",
            "",
            "## Seeds",
        ]
        for k, v in self.seeds.items():
            lines.append(f"- **{k}**: {v}")
        lines.append("")
        lines.append("## Package Versions")
        for pkg, ver in self.package_versions.items():
            lines.append(f"- **{pkg}**: {ver}")
        lines.append("")
        lines.append("## Artifact Hashes")
        if self.artifact_hashes:
            for artifact, h in self.artifact_hashes.items():
                lines.append(f"- **{artifact}**: {h}")
        else:
            lines.append("- No artifact hashes recorded.")
        lines.append("")
        lines.append("## Rerun Instructions")
        for instruction in self.rerun_instructions:
            lines.append(instruction)
        lines.append("")
        if self.notes:
            lines.append(f"## Notes\n{self.notes}\n")
        lines.append("> **Disclaimer**: Reproducibility instructions are provided in good faith. "
                     "Environmental differences (hardware, OS, dependency versions) may yield different results. "
                     "This is not investment advice.\n")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "git_commit": self.git_commit,
            "python_version": self.python_version,
            "platform": self.platform,
            "seeds": self.seeds,
            "package_versions": self.package_versions,
            "artifact_hashes": self.artifact_hashes,
            "rerun_instructions": self.rerun_instructions,
            "notes": self.notes,
        }
