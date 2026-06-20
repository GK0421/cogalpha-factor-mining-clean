"""Tests for paper report CLI."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from cogalpha.cli.paper_report import run_from_args, main, _build_sample_config
from cogalpha.reporting.paper_report_config import PaperReportConfig


class TestPaperReportCLI:
    def test_build_sample_config(self):
        cfg = _build_sample_config("run_1")
        assert cfg.run_id == "run_1"
        assert cfg.sample_mode is True
        assert cfg.data_source == "synthetic"

    def test_run_from_args_sample(self, tmp_path, capsys):
        args = SimpleNamespace(
            config="",
            run_id="cli_test",
            sample=True,
            output_root=str(tmp_path / "out"),
            dry_run=False,
        )
        rc = run_from_args(args)
        assert rc == 0
        captured = capsys.readouterr()
        assert "Paper report generated" in captured.out
        assert "cli_test" in captured.out

    def test_run_from_args_dry_run(self, capsys):
        args = SimpleNamespace(
            config="",
            run_id="dry",
            sample=True,
            output_root="outputs/paper_reporting",
            dry_run=True,
        )
        rc = run_from_args(args)
        assert rc == 0
        captured = capsys.readouterr()
        assert "Dry run" in captured.out
        assert "paper_report_default" not in captured.out

    def test_run_from_args_with_config(self, tmp_path, capsys):
        config_path = tmp_path / "cfg.yaml"
        config_path.write_text(yaml.safe_dump({
            "run_id": "yaml_run",
            "output_root": str(tmp_path / "out"),
            "sample_mode": True,
        }))
        args = SimpleNamespace(
            config=str(config_path),
            run_id="ignored",
            sample=False,
            output_root="outputs/paper_reporting",
            dry_run=False,
        )
        rc = run_from_args(args)
        assert rc == 0
        captured = capsys.readouterr()
        assert "yaml_run" in captured.out

    def test_main_exits_zero(self, monkeypatch, tmp_path, capsys):
        # Patch sys.argv to simulate CLI call
        monkeypatch.setattr(sys, "argv", [
            "paper_report.py", "--sample", "--run-id", "monkey_test",
            "--output-root", str(tmp_path / "out"),
        ])
        with pytest.raises(SystemExit) as exc:
            main()
        assert exc.value.code == 0

    def test_cli_default_without_sample(self, tmp_path, capsys):
        args = SimpleNamespace(
            config="",
            run_id="default_test",
            sample=False,
            output_root=str(tmp_path / "out"),
            dry_run=False,
        )
        rc = run_from_args(args)
        assert rc == 0
        captured = capsys.readouterr()
        assert "default_test" in captured.out

    def test_cli_output_files_exist(self, tmp_path):
        args = SimpleNamespace(
            config="",
            run_id="file_test",
            sample=True,
            output_root=str(tmp_path / "out"),
            dry_run=False,
        )
        run_from_args(args)
        out_dir = tmp_path / "out" / "file_test"
        assert out_dir.exists()
        assert (out_dir / "index.md").exists()
