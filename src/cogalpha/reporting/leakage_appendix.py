"""Leakage control documentation appendix."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class LeakageAppendix:
    """Appendix documenting leakage detection and prevention controls."""

    leakage_detector_class: str = "cogalpha.factors.leakage.LeakageDetector"
    detection_rules: list[str] = field(default_factory=list)
    prevention_measures: list[str] = field(default_factory=list)
    audit_results: list[dict] = field(default_factory=list)
    notes: str = ""

    def __post_init__(self):
        if not self.detection_rules:
            self.detection_rules = [
                "Future-return references in factor code (e.g., 'fwd_return', 'future').",
                "Look-ahead window exceeding forward horizon.",
                "Direct use of target variable in feature expression.",
                "Date-shift operations that align with future labels.",
            ]
        if not self.prevention_measures:
            self.prevention_measures = [
                "Static code analysis for forbidden identifiers.",
                "Sandboxed execution with restricted builtins.",
                "Post-execution metadata scan for target leakage.",
                "Quality checker rejection of factors with leakage_status='failed'.",
            ]

    def to_markdown(self) -> str:
        lines = [
            "# Appendix: Leakage Control",
            "",
            f"- **Leakage Detector**: {self.leakage_detector_class}",
            "",
            "## Detection Rules",
        ]
        for rule in self.detection_rules:
            lines.append(f"- {rule}")
        lines.append("")
        lines.append("## Prevention Measures")
        for measure in self.prevention_measures:
            lines.append(f"- {measure}")
        lines.append("")
        if self.audit_results:
            lines.append("## Audit Results")
            for result in self.audit_results:
                factor_id = result.get("factor_id", "unknown")
                status = result.get("status", "unknown")
                lines.append(f"- **{factor_id}**: {status}")
            lines.append("")
        if self.notes:
            lines.append(f"## Notes\n{self.notes}\n")
        lines.append("> **Disclaimer**: Leakage controls are best-effort and not exhaustive. "
                     "Independent verification of factor code is strongly encouraged. "
                     "This appendix does not guarantee absence of data leakage. "
                     "This is not investment advice.\n")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "leakage_detector_class": self.leakage_detector_class,
            "detection_rules": self.detection_rules,
            "prevention_measures": self.prevention_measures,
            "audit_results": self.audit_results,
            "notes": self.notes,
        }
