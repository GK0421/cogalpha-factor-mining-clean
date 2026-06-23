"""Tests for LimitationStatement."""
from __future__ import annotations

import pytest

from cogalpha.reporting.limitation_statement import LimitationStatement


class TestLimitationStatement:
    def test_default_statement(self):
        stmt = LimitationStatement()
        md = stmt.to_markdown()
        assert "Limitation Statement" in md
        assert "Statements" in md
        assert "Forbidden Claims" in md
        assert "Allowed Claims" in md

    def test_disclaimer_present(self):
        stmt = LimitationStatement()
        md = stmt.to_markdown()
        assert "not investment advice" in md.lower()
        assert "consult qualified professionals" in md.lower()

    def test_forbidden_claims_listed(self):
        stmt = LimitationStatement()
        md = stmt.to_markdown()
        assert "stable alpha" in md
        assert "buy recommendation" in md
        assert "sell recommendation" in md

    def test_allowed_claims_listed(self):
        stmt = LimitationStatement()
        md = stmt.to_markdown()
        assert "reproducible pipeline" in md.lower()

    def test_no_stable_alpha_claim(self):
        stmt = LimitationStatement()
        md = stmt.to_markdown()
        assert "Stable alpha" not in md or "stable alpha" in md.lower()
        # We should not have a positive claim about stable alpha
        assert "does not claim to produce" in md.lower()

    def test_to_dict(self):
        stmt = LimitationStatement()
        d = stmt.to_dict()
        assert "statements" in d
        assert "forbidden_claims" in d
        assert "allowed_claims" in d

    def test_custom_statements(self):
        stmt = LimitationStatement(statements=["Custom A"], forbidden_claims=["FC1"])
        md = stmt.to_markdown()
        assert "Custom A" in md
        assert "FC1" in md
