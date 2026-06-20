"""Tests for ModelCard."""
from __future__ import annotations

import pytest

from cogalpha.reporting.model_card import ModelCard


class TestModelCard:
    def test_default_card(self):
        card = ModelCard()
        md = card.to_markdown()
        assert "Model Card: LLM Abstraction Layer" in md
        assert "mock" in md
        assert "limitations" in md.lower()

    def test_no_performance_claims(self):
        card = ModelCard()
        md = card.to_markdown()
        # "outperformance" and "alpha" may appear in negations like "no claims about..."
        # We just check there are no positive alpha/performance claims
        assert "guaranteed" not in md.lower()
        assert "risk-free" not in md.lower()

    def test_disclaimer_present(self):
        card = ModelCard()
        md = card.to_markdown()
        assert "not investment advice" in md.lower()

    def test_custom_fields(self):
        card = ModelCard(
            provider_name="openai",
            model_name="gpt-4o-mini",
            base_url="https://api.openai.com/v1",
            temperature=0.5,
        )
        md = card.to_markdown()
        assert "openai" in md
        assert "gpt-4o-mini" in md
        assert "0.5" in md

    def test_intended_use(self):
        card = ModelCard()
        md = card.to_markdown()
        assert "Intended Use" in md
        assert "Research" in md or "prototyping" in md.lower()

    def test_ethical_considerations(self):
        card = ModelCard()
        md = card.to_markdown()
        assert "Ethical Considerations" in md
        assert "personal data" in md.lower() or "discriminatory" in md.lower()

    def test_to_dict(self):
        card = ModelCard(provider_name="p", model_name="m")
        d = card.to_dict()
        assert d["provider_name"] == "p"
        assert d["model_name"] == "m"
        assert "limitations" in d
