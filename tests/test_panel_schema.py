"""Tests for panel schema validation."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from cogalpha.data.panel_schema import PanelSchemaValidator, REQUIRED_COLUMNS
from tests.synthetic_data import make_synthetic_panel


class TestPanelSchemaValidator:
    def test_valid_panel_passes(self):
        df = make_synthetic_panel()
        validator = PanelSchemaValidator()
        report = validator.validate(df)
        assert report.is_valid is True
        assert report.missing_required == []
        assert report.duplicate_rows == 0

    def test_missing_required_columns_fails(self):
        df = make_synthetic_panel()
        df = df.drop(columns=["volume"])
        validator = PanelSchemaValidator()
        report = validator.validate(df)
        assert report.is_valid is False
        assert "volume" in report.missing_required

    def test_unexpected_columns_warns(self):
        df = make_synthetic_panel()
        df["extra_col"] = 1
        validator = PanelSchemaValidator()
        report = validator.validate(df)
        assert report.is_valid is True
        assert "extra_col" in report.unexpected_columns
        assert len(report.warnings) > 0

    def test_duplicate_rows_fails(self):
        df = make_synthetic_panel()
        df = pd.concat([df, df.iloc[:5]], ignore_index=True)
        validator = PanelSchemaValidator()
        report = validator.validate(df)
        assert report.is_valid is False
        assert report.duplicate_rows == 5

    def test_negative_close_fails(self):
        df = make_synthetic_panel()
        df.loc[0, "close"] = -1.0
        validator = PanelSchemaValidator()
        report = validator.validate(df)
        assert report.is_valid is False
        assert report.negative_close_count == 1

    def test_negative_volume_fails(self):
        df = make_synthetic_panel()
        df.loc[0, "volume"] = -100
        validator = PanelSchemaValidator()
        report = validator.validate(df)
        assert report.is_valid is False
        assert report.negative_volume_count == 1

    def test_non_numeric_close_fails(self):
        df = make_synthetic_panel()
        df.loc[0, "close"] = "abc"
        validator = PanelSchemaValidator()
        report = validator.validate(df)
        assert report.is_valid is False
        assert report.numeric_parse_errors > 0

    def test_date_parse_error_fails(self):
        df = make_synthetic_panel()
        df.loc[0, "date"] = "not-a-date"
        validator = PanelSchemaValidator()
        report = validator.validate(df)
        assert report.is_valid is False
        assert report.date_parse_errors > 0

    def test_validate_silent_returns_bool(self):
        df = make_synthetic_panel()
        validator = PanelSchemaValidator()
        assert validator.validate_silent(df) is True

    def test_empty_dataframe_fails(self):
        df = pd.DataFrame()
        validator = PanelSchemaValidator()
        report = validator.validate(df)
        assert report.is_valid is False
        assert len(report.missing_required) == len(REQUIRED_COLUMNS)

    def test_report_to_dict(self):
        df = make_synthetic_panel()
        validator = PanelSchemaValidator()
        report = validator.validate(df)
        d = report.to_dict()
        assert d["is_valid"] is True
        assert "missing_required" in d

    def test_all_required_columns_present(self):
        df = make_synthetic_panel()
        cols = set(df.columns)
        assert REQUIRED_COLUMNS.issubset(cols)
