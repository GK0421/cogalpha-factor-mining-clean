"""No-feedback rule documentation appendix."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class NoFeedbackAppendix:
    """Appendix documenting the no-feedback rule and its enforcement."""

    no_feedback_enabled: bool = True
    contract_class: str = "cogalpha.holdout.holdout_contract.HoldoutContract"
    guard_class: str = "cogalpha.holdout.contamination_guard.ContaminationGuard"
    forbidden_actions: list[str] = field(default_factory=list)
    enforcement_mechanisms: list[str] = field(default_factory=list)
    audit_result: dict = field(default_factory=dict)
    notes: str = ""

    def __post_init__(self):
        if not self.forbidden_actions:
            self.forbidden_actions = [
                "Using holdout metrics to update factor rank_score.",
                "Using holdout metrics to select parents for mutation or crossover.",
                "Using holdout metrics to tune evolution hyperparameters.",
                "Writing holdout metrics back to train_metrics or test_metrics.",
                "Modifying the frozen factor library during or after holdout audit.",
                "Using holdout diagnostics to discard or promote factors in the elite pool.",
            ]
        if not self.enforcement_mechanisms:
            self.enforcement_mechanisms = [
                "Immutable HoldoutContract with no_feedback=True.",
                "ContaminationGuard checks library hash before and after audit.",
                "FrozenFactorLibrary blocks mutation via __setattr__ guards.",
                "Holdout metric keys are prefixed with 'holdout_' and forbidden in evolution.",
                "Audit trail is written to immutable log files.",
            ]

    def to_markdown(self) -> str:
        lines = [
            "# Appendix: No-Feedback Rule",
            "",
            f"- **No Feedback Enabled**: {self.no_feedback_enabled}",
            f"- **Contract Class**: {self.contract_class}",
            f"- **Guard Class**: {self.guard_class}",
            "",
            "## Forbidden Actions",
        ]
        for action in self.forbidden_actions:
            lines.append(f"- {action}")
        lines.append("")
        lines.append("## Enforcement Mechanisms")
        for mechanism in self.enforcement_mechanisms:
            lines.append(f"- {mechanism}")
        lines.append("")
        if self.audit_result:
            lines.append("## Audit Result")
            passed = self.audit_result.get("passed", "N/A")
            lines.append(f"- **Guard Passed**: {passed}")
            violations = self.audit_result.get("violations", [])
            if violations:
                lines.append("- **Violations**:")
                for v in violations:
                    lines.append(f"  - {v}")
            else:
                lines.append("- **Violations**: None detected.")
            lines.append("")
        if self.notes:
            lines.append(f"## Notes\n{self.notes}\n")
        lines.append("> **Disclaimer**: The no-feedback rule is a research integrity control. "
                     "It does not imply that holdout metrics are unbiased or that the model is validated. "
                     "This is not investment advice.\n")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "no_feedback_enabled": self.no_feedback_enabled,
            "contract_class": self.contract_class,
            "guard_class": self.guard_class,
            "forbidden_actions": self.forbidden_actions,
            "enforcement_mechanisms": self.enforcement_mechanisms,
            "audit_result": self.audit_result,
            "notes": self.notes,
        }
