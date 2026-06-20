"""Tests for FactorCard."""
from __future__ import annotations

import pytest

from cogalpha.reporting.factor_card import FactorCard
from cogalpha.factors.object import FactorObject


class TestFactorCard:
    def _make_factor(self, **kwargs):
        defaults = dict(
            factor_id="f1",
            agent_id="a1",
            mode="mild",
            raw_response="",
            raw_code="def factor(df):\n    return df['close']",
            status="elite",
            train_metrics={"ic": 0.05, "rankic": 0.04},
        )
        defaults.update(kwargs)
        return FactorObject(**defaults)

    def test_to_markdown(self):
        f = self._make_factor()
        card = FactorCard(factor=f, holdout_metrics={"holdout_mean_ic": 0.03})
        md = card.to_markdown()
        assert "Factor Card: f1" in md
        assert "f1" in md
        assert "a1" in md
        assert "elite" in md
        assert "0.05" in md
        assert "holdout_mean_ic" in md
        assert "0.03" in md

    def test_holdout_diagnostic_disclaimer(self):
        f = self._make_factor()
        card = FactorCard(factor=f, holdout_metrics={"holdout_mean_ic": 0.01})
        md = card.to_markdown()
        assert "diagnostic only" in md.lower()
        assert "not be used to select" in md.lower()

    def test_no_investment_advice(self):
        f = self._make_factor()
        card = FactorCard(factor=f)
        md = card.to_markdown()
        assert "investment advice" in md.lower()
        assert "not investment advice" in md.lower() or "does not constitute" in md.lower()

    def test_no_train_metrics(self):
        f = self._make_factor(train_metrics={})
        card = FactorCard(factor=f)
        md = card.to_markdown()
        assert "No train metrics available" in md

    def test_no_holdout_metrics(self):
        f = self._make_factor()
        card = FactorCard(factor=f, holdout_metrics={})
        md = card.to_markdown()
        assert "No holdout metrics available" in md

    def test_to_dict(self):
        f = self._make_factor()
        card = FactorCard(factor=f, holdout_metrics={"x": 1})
        d = card.to_dict()
        assert d["card_id"] == "card_f1"
        assert d["holdout_metrics"]["x"] == 1

    def test_card_id_auto(self):
        f = self._make_factor(factor_id="abc")
        card = FactorCard(factor=f)
        assert card.card_id == "card_abc"

    def test_parent_ids(self):
        f = self._make_factor(parent_ids=["p1", "p2"])
        card = FactorCard(factor=f)
        md = card.to_markdown()
        assert "p1" in md
        assert "p2" in md

    def test_no_parents(self):
        f = self._make_factor(parent_ids=[])
        card = FactorCard(factor=f)
        md = card.to_markdown()
        assert "None (initial generation)" in md
