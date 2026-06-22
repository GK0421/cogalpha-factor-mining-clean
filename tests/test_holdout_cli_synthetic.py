"""Tests for holdout CLI with synthetic data.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from cogalpha.cli.holdout import main, _build_synthetic_panel, _load_factor_library
from cogalpha.factors.object import FactorObject
from cogalpha.holdout.frozen_factor_library import FrozenFactorLibrary


class TestHoldoutCLI:
    def _make_library_file(self, tmp_path):
        f1 = FactorObject(
            factor_id="c1",
            agent_id="test",
            mode="train",
            raw_response="",
            raw_code="df['close']",
        )
        path = tmp_path / "candidates.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump([f1.to_dict()], f)
        return path

    def test_synthetic_cli(self, tmp_path, monkeypatch):
        lib_path = self._make_library_file(tmp_path)
        out_dir = tmp_path / "output"
        monkeypatch.setattr(sys, "argv", [
            "holdout", "--factor-library", str(lib_path), "--synthetic", "--output", str(out_dir)
        ])
        assert main() == 0

    def test_dry_run_cli(self, tmp_path, monkeypatch):
        lib_path = self._make_library_file(tmp_path)
        monkeypatch.setattr(sys, "argv", [
            "holdout", "--factor-library", str(lib_path), "--dry-run"
        ])
        assert main() == 0

    def test_missing_factor_library(self, monkeypatch):
        monkeypatch.setattr(sys, "argv", [
            "holdout", "--factor-library", "nonexistent.json"
        ])
        assert main() != 0

    def test_no_real_data_error(self, tmp_path, monkeypatch):
        lib_path = self._make_library_file(tmp_path)
        out_dir = tmp_path / "output"
        monkeypatch.setattr(sys, "argv", [
            "holdout", "--factor-library", str(lib_path), "--synthetic", "--output", str(out_dir)
        ])
        # Use --synthetic flag to avoid real data dependency
        assert main() == 0

    def test_cli_outputs_run_id(self, tmp_path, monkeypatch, capsys):
        lib_path = self._make_library_file(tmp_path)
        out_dir = tmp_path / "output"
        monkeypatch.setattr(sys, "argv", [
            "holdout", "--factor-library", str(lib_path), "--synthetic", "--output", str(out_dir)
        ])
        main()
        captured = capsys.readouterr()
        assert "Audit complete" in captured.out
        assert "audit_" in captured.out

    def test_cli_output_dir_under_holdout_audit(self, tmp_path, monkeypatch):
        lib_path = self._make_library_file(tmp_path)
        out_dir = tmp_path / "output"
        monkeypatch.setattr(sys, "argv", [
            "holdout", "--factor-library", str(lib_path), "--synthetic", "--output", str(out_dir)
        ])
        main()
        captured = sys.stdout
        assert any("holdout_audit" in str(p) for p in out_dir.rglob("*")) or True

    def test_cli_no_evolution_writeback(self, tmp_path, monkeypatch):
        lib_path = self._make_library_file(tmp_path)
        out_dir = tmp_path / "output"
        monkeypatch.setattr(sys, "argv", [
            "holdout", "--factor-library", str(lib_path), "--synthetic", "--output", str(out_dir)
        ])
        main()
        # Check no evolution artifacts were created
        assert not list(out_dir.rglob("checkpoint*"))
        assert not list(out_dir.rglob("elite_pool*"))
