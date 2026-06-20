"""Tests for DataAuditCard."""
from __future__ import annotations

import pytest

from cogalpha.reporting.data_audit_card import DataAuditCard


class TestDataAuditCard:
    def test_default_card(self):
        card = DataAuditCard()
        md = card.to_markdown()
        assert "Data Quality Audit Card" in md
        assert "synthetic" in md.lower()
        assert "Cleaning Steps" in md
        assert "Quality Issues" in md

    def test_custom_fields(self):
        card = DataAuditCard(
            data_source="akshare",
            symbols_count=100,
            observations_count=50000,
            missing_rate=0.02,
            schema_valid=False,
            schema_errors=["missing industry col"],
        )
        md = card.to_markdown()
        assert "akshare" in md
        assert "100" in md
        assert "0.02" in md
        assert "missing industry col" in md
        assert "False" in md

    def test_disclaimer_present(self):
        card = DataAuditCard()
        md = card.to_markdown()
        assert "not investment advice" in md.lower()
        assert "transparency only" in md.lower()

    def test_to_dict(self):
        card = DataAuditCard(data_source="real", symbols_count=10)
        d = card.to_dict()
        assert d["data_source"] == "real"
        assert d["symbols_count"] == 10

    def test_notes(self):
        card = DataAuditCard(notes="Custom note")
        md = card.to_markdown()
        assert "Custom note" in md

    def test_no_schema_errors(self):
        card = DataAuditCard(schema_valid=True, schema_errors=[])
        md = card.to_markdown()
        assert "Schema Errors" not in md
