"""Model card documenting the LLM abstraction layer."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ModelCard:
    """Documentation card for the LLM/model abstraction layer.

    Describes the provider interface without claiming performance superiority.
    """
    provider_name: str = "mock"
    model_name: str = "mock-llm"
    base_url: str = ""
    temperature: float = 0.7
    max_tokens: int = 2048
    max_concurrent_requests: int = 5
    timeout: int = 60
    description: str = ""
    intended_use: str = ""
    limitations: list[str] = field(default_factory=list)
    ethical_considerations: list[str] = field(default_factory=list)
    caveats: list[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.description:
            self.description = (
                "The LLM abstraction layer provides a unified interface for factor generation. "
                "It does not guarantee predictive performance."
            )
        if not self.intended_use:
            self.intended_use = (
                "Research prototyping and methodology documentation. "
                "Not intended for production trading decisions."
            )
        if not self.limitations:
            self.limitations = [
                "LLM-generated factors may not be economically meaningful.",
                "Temperature and sampling randomness affect reproducibility.",
                "Model outputs are not validated for financial correctness.",
            ]
        if not self.ethical_considerations:
            self.ethical_considerations = [
                "No personal data is used in factor generation.",
                "All data is synthetic or publicly available market data.",
                "No discriminatory features are intentionally engineered.",
            ]
        if not self.caveats:
            self.caveats = [
                "Provider configurations may change between versions.",
                "API rate limits and costs were not modeled in this report.",
                "Switching providers may yield different factor populations.",
            ]

    def to_markdown(self) -> str:
        lines = [
            "# Model Card: LLM Abstraction Layer",
            "",
            f"- **Provider**: {self.provider_name}",
            f"- **Model**: {self.model_name}",
            f"- **Base URL**: {self.base_url or 'N/A'}",
            f"- **Temperature**: {self.temperature}",
            f"- **Max Tokens**: {self.max_tokens}",
            f"- **Max Concurrent Requests**: {self.max_concurrent_requests}",
            f"- **Timeout**: {self.timeout}s",
            "",
            "## Description",
            self.description,
            "",
            "## Intended Use",
            self.intended_use,
            "",
            "## Limitations",
        ]
        for lim in self.limitations:
            lines.append(f"- {lim}")
        lines.append("")
        lines.append("## Ethical Considerations")
        for eth in self.ethical_considerations:
            lines.append(f"- {eth}")
        lines.append("")
        lines.append("## Caveats")
        for c in self.caveats:
            lines.append(f"- {c}")
        lines.append("")
        lines.append("> **Disclaimer**: This model card describes the interface, not the performance. "
                     "No claims about alpha generation, outperformance, or predictive accuracy are made. "
                     "This is not investment advice.\n")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "provider_name": self.provider_name,
            "model_name": self.model_name,
            "base_url": self.base_url,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "max_concurrent_requests": self.max_concurrent_requests,
            "timeout": self.timeout,
            "description": self.description,
            "intended_use": self.intended_use,
            "limitations": self.limitations,
            "ethical_considerations": self.ethical_considerations,
            "caveats": self.caveats,
        }
