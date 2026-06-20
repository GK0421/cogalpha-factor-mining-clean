"""Tests for CLI evaluate-train command."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from cogalpha.cli.evaluate_train import main, _load_candidates, _build_synthetic_panel, _summarize_results
from cogalpha.evaluation.evaluation_result import EvaluationResult


class TestCLIHelpers:
    def test_build_synthetic_panel(self):
        panel = _build_synthetic_panel(n_dates=10, n_symbols=5)
        assert len(panel) == 50
        assert "date" in panel.columns
        assert "symbol" in panel.columns
        assert "close" in panel.columns

    def test_summarize_results(self):
        results = [
            EvaluationResult(factor_id="f1", train_metrics={"train_mean_ic": 0.05}, status="ok"),
            EvaluationResult(factor_id="f2", train_metrics={"train_mean_ic": 0.03}, status="ok"),
            EvaluationResult(factor_id="f3", train_metrics={}, status="error", error="fail"),
        ]
        summary = _summarize_results(results)
        assert summary["total"] == 3
        assert summary["valid"] == 2
        assert summary["invalid"] == 1
        assert summary["best_mean_ic"] == pytest.approx(0.05, abs=0.01)

    def test_load_candidates(self, tmp_path):
        data = [
            {"factor_id": "c1", "expression": "df['close']"},
            {"factor_id": "c2", "expression": "df['open']"},
        ]
        path = tmp_path / "candidates.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        candidates = _load_candidates(str(path))
        assert len(candidates) == 2
        assert candidates[0].factor_id == "c1"


class TestCLIMain:
    def test_dry_run(self, tmp_path, monkeypatch):
        data = [{"factor_id": "c1", "expression": "df['close']"}]
        cand_path = tmp_path / "candidates.json"
        with open(cand_path, "w", encoding="utf-8") as f:
            json.dump(data, f)

        monkeypatch.setattr(sys, "argv", [
            "evaluate_train", "--candidates", str(cand_path), "--dry-run"
        ])
        assert main() == 0

    def test_synthetic_run(self, tmp_path, monkeypatch):
        data = [{"factor_id": "c1", "expression": "df['close']"}]
        cand_path = tmp_path / "candidates.json"
        with open(cand_path, "w", encoding="utf-8") as f:
            json.dump(data, f)

        out_dir = tmp_path / "output"
        monkeypatch.setattr(sys, "argv", [
            "evaluate_train", "--candidates", str(cand_path), "--synthetic", "--output", str(out_dir)
        ])
        assert main() == 0
        assert any(out_dir.iterdir())

    def test_missing_candidates_file(self, monkeypatch):
        monkeypatch.setattr(sys, "argv", [
            "evaluate_train", "--candidates", "nonexistent.json"
        ])
        with pytest.raises(FileNotFoundError):
            main()
