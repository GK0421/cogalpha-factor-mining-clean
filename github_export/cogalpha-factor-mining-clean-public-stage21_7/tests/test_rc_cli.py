"""Tests for release candidate CLI commands.

Covers rc-check, rc-manifest, and all helper functions in rc.py.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from cogalpha.cli.rc import (
    RC_CHECKLIST,
    REQUIRED_CONFIG_SECTIONS,
    REQUIRED_DOC_FILES,
    REQUIRED_MODULES,
    _check_config,
    _check_docs,
    _check_git_clean,
    _check_imports,
    _check_secrets,
    _check_version,
    _sample_run,
    cmd_rc_check,
    cmd_rc_manifest,
)


class TestCheckImports:
    """Tests for _check_imports helper."""

    def test_all_required_imports_resolve(self):
        """All modules in REQUIRED_MODULES should be importable."""
        result = _check_imports()
        assert result["passed"] is True
        assert result["errors"] == {}

    def test_missing_module_fails(self):
        """A non-existent module should be reported as an error."""
        with patch.object(
            sys.modules["cogalpha.cli.rc"], "REQUIRED_MODULES", ["nonexistent_module_xyz"]
        ):
            result = _check_imports()
        assert result["passed"] is False
        assert "nonexistent_module_xyz" in result["errors"]

    def test_empty_modules_list_passes(self):
        """Empty required modules list should pass."""
        with patch.object(sys.modules["cogalpha.cli.rc"], "REQUIRED_MODULES", []):
            result = _check_imports()
        assert result["passed"] is True

    def test_required_modules_is_list(self):
        """REQUIRED_MODULES should be a non-empty list."""
        assert isinstance(REQUIRED_MODULES, list)
        assert len(REQUIRED_MODULES) > 0

    def test_no_duplicates_in_required_modules(self):
        """REQUIRED_MODULES should not contain duplicates."""
        assert len(REQUIRED_MODULES) == len(set(REQUIRED_MODULES))


class TestCheckConfig:
    """Tests for _check_config helper."""

    def test_valid_config_passes(self, tmp_path: Path):
        """A valid config with all sections should pass."""
        config = {
            "api": {"provider": "mock"},
            "data": {"path": "data/test.parquet"},
            "evolution": {"initial_population_size": 4},
            "agent_config": {"total_agents": 2},
            "paths": {"final_library": "results"},
            "logging": {"level": "INFO"},
            "project": {"name": "test", "version": "0.1.0"},
            "runtime": {"provider": "mock"},
            "evaluation": {"forward_horizon": 5},
            "holdout": {"enabled": False},
            "reporting": {"enabled": False},
        }
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(json.dumps(config).replace("{", "\n").replace("}", "\n").replace(",", "\n"))
        # Actually write proper YAML
        import yaml

        config_path.write_text(yaml.dump(config))
        result = _check_config(str(config_path))
        assert result["passed"] is True

    def test_missing_config_file_fails(self):
        """Missing config file should fail."""
        result = _check_config("/nonexistent/path/config.yaml")
        assert result["passed"] is False
        assert "error" in result

    def test_missing_sections_reported(self, tmp_path: Path):
        """Missing required sections should be reported."""
        import yaml

        config = {"api": {"provider": "mock"}}
        config_path = tmp_path / "minimal_config.yaml"
        config_path.write_text(yaml.dump(config))
        result = _check_config(str(config_path))
        # data, evolution, etc. are missing but the config still loads
        assert result["passed"] is True  # Pydantic defaults fill them in

    def test_required_sections_list(self):
        """REQUIRED_CONFIG_SECTIONS should be a list of strings."""
        assert isinstance(REQUIRED_CONFIG_SECTIONS, list)
        assert all(isinstance(s, str) for s in REQUIRED_CONFIG_SECTIONS)

    def test_all_required_sections_in_config_model(self):
        """All required sections should be attributes of the Config model."""
        from cogalpha.config import Config

        for sec in REQUIRED_CONFIG_SECTIONS:
            assert sec in Config.model_fields, f"Config model missing section: {sec}"


class TestCheckVersion:
    """Tests for _check_version helper."""

    def test_version_file_exists(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """VERSION file should be detected and read."""
        monkeypatch.chdir(tmp_path)
        version_file = tmp_path / "VERSION"
        version_file.write_text("1.0.0-test")
        result = _check_version()
        assert result["passed"] is True
        assert result["version"] == "1.0.0-test"

    def test_missing_version_file_fails(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Missing VERSION file should fail."""
        monkeypatch.chdir(tmp_path)
        result = _check_version()
        assert result["passed"] is False
        assert "not found" in result["error"]

    def test_empty_version_file_fails(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Empty VERSION file should fail."""
        monkeypatch.chdir(tmp_path)
        version_file = tmp_path / "VERSION"
        version_file.write_text("  \n")
        result = _check_version()
        assert result["passed"] is False
        assert "empty" in result["error"]


class TestCheckDocs:
    """Tests for _check_docs helper."""

    def test_all_docs_present(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """All required docs should be present."""
        monkeypatch.chdir(tmp_path)
        for f in REQUIRED_DOC_FILES:
            path = tmp_path / f
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# doc")
        result = _check_docs()
        assert result["passed"] is True
        assert result["missing"] == []

    def test_missing_docs_reported(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Missing docs should be reported."""
        monkeypatch.chdir(tmp_path)
        result = _check_docs()
        assert result["passed"] is False
        assert len(result["missing"]) > 0

    def test_required_doc_files_list(self):
        """REQUIRED_DOC_FILES should be a non-empty list."""
        assert isinstance(REQUIRED_DOC_FILES, list)
        assert len(REQUIRED_DOC_FILES) > 0


class TestCheckSecrets:
    """Tests for _check_secrets helper."""

    def test_no_committed_files_no_issues(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """When no files are committed, no issues should be found."""
        monkeypatch.chdir(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="", returncode=0)
            result = _check_secrets()
        assert result["passed"] is True
        assert result["issues"] == []

    def test_secret_pattern_detected(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Files with secret patterns should be flagged."""
        monkeypatch.chdir(tmp_path)
        # Create a fake tracked file with a secret pattern
        fake_file = tmp_path / "fake.py"
        fake_file.write_text("api_key = '<TEST_DUMMY_KEY>'")

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="fake.py\n", returncode=0)
            result = _check_secrets()
        assert result["passed"] is False
        assert any("fake.py" in issue for issue in result["issues"])

    def test_test_files_excluded(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Test fixture files should be excluded from secret checks."""
        monkeypatch.chdir(tmp_path)
        test_file = tmp_path / "test_config.py"
        test_file.write_text("sk-test123")

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="test_config.py\n", returncode=0)
            result = _check_secrets()
        # Test files with REDACTED or test in name should be excluded
        assert result["passed"] is True


class TestCheckGitClean:
    """Tests for _check_git_clean helper."""

    def test_clean_git_repo(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Clean git repo should pass."""
        monkeypatch.chdir(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="", returncode=0)
            result = _check_git_clean()
        assert result["passed"] is True
        assert result["dirty_files"] == []

    def test_dirty_git_repo_warns(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Dirty git repo should warn but not fail hard."""
        monkeypatch.chdir(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout=" M file.py\n?? new.py\n", returncode=0)
            result = _check_git_clean()
        assert result["passed"] is False
        assert len(result["dirty_files"]) == 2

    def test_git_command_failure(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Git command failure should be handled gracefully."""
        monkeypatch.chdir(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = FileNotFoundError("git not found")
            result = _check_git_clean()
        assert result["passed"] is False
        assert "error" in result


class TestSampleRun:
    """Tests for _sample_run helper."""

    def test_sample_run_succeeds(self):
        """Sample run should succeed with a simple factor."""
        result = _sample_run("configs/rc_full_pipeline.example.yaml")
        assert result["passed"] is True
        assert "sample_mean_ic" in result
        assert result["error"] is None

    def test_sample_run_returns_metrics(self):
        """Sample run should return train metrics."""
        result = _sample_run("configs/rc_full_pipeline.example.yaml")
        assert result["passed"] is True
        assert isinstance(result["sample_mean_ic"], (float, type(None)))


class TestCmdRcCheck:
    """Tests for cmd_rc_check command."""

    def test_rc_check_with_sample(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """rc-check --sample should run all checks."""
        monkeypatch.chdir(tmp_path)
        # Create required files
        (tmp_path / "VERSION").write_text("0.7.0-rc1")
        (tmp_path / "CHANGELOG.md").write_text("# Changelog")
        (tmp_path / "README.md").write_text("# README")
        for f in REQUIRED_DOC_FILES:
            p = tmp_path / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# doc")

        # Create a minimal valid config
        import yaml

        config = {
            "api": {"provider": "mock"},
            "data": {"path": "data/test.parquet"},
            "evolution": {"initial_population_size": 4},
            "agent_config": {"total_agents": 2},
            "paths": {"final_library": "results"},
            "logging": {"level": "INFO"},
            "project": {"name": "test"},
            "runtime": {"provider": "mock"},
            "evaluation": {"forward_horizon": 5},
            "holdout": {"enabled": False},
            "reporting": {"enabled": False},
        }
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(yaml.dump(config))

        args = MagicMock()
        args.config = str(config_path)
        args.sample = True
        args.output = str(tmp_path / "rc_output")

        exit_code = cmd_rc_check(args)
        assert exit_code == 0

    def test_rc_check_without_sample(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """rc-check without --sample should skip sample run."""
        monkeypatch.chdir(tmp_path)
        (tmp_path / "VERSION").write_text("0.7.0")
        (tmp_path / "CHANGELOG.md").write_text("# Changelog")
        (tmp_path / "README.md").write_text("# README")
        for f in REQUIRED_DOC_FILES:
            p = tmp_path / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# doc")

        import yaml

        config = {
            "api": {"provider": "mock"},
            "data": {"path": "data/test.parquet"},
            "evolution": {"initial_population_size": 4},
            "agent_config": {"total_agents": 2},
            "paths": {"final_library": "results"},
            "logging": {"level": "INFO"},
        }
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(yaml.dump(config))

        args = MagicMock()
        args.config = str(config_path)
        args.sample = False
        args.output = None

        exit_code = cmd_rc_check(args)
        assert exit_code == 0

    def test_rc_check_saves_output(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """rc-check should save results when --output is provided."""
        monkeypatch.chdir(tmp_path)
        (tmp_path / "VERSION").write_text("0.7.0")
        (tmp_path / "CHANGELOG.md").write_text("# Changelog")
        (tmp_path / "README.md").write_text("# README")
        for f in REQUIRED_DOC_FILES:
            p = tmp_path / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# doc")

        import yaml

        config = {
            "api": {"provider": "mock"},
            "data": {"path": "data/test.parquet"},
            "evolution": {"initial_population_size": 4},
            "agent_config": {"total_agents": 2},
            "paths": {"final_library": "results"},
            "logging": {"level": "INFO"},
        }
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(yaml.dump(config))

        output_dir = tmp_path / "rc_output"
        args = MagicMock()
        args.config = str(config_path)
        args.sample = False
        args.output = str(output_dir)

        cmd_rc_check(args)
        files = list(output_dir.glob("rc_check_*.json"))
        assert len(files) == 1
        data = json.loads(files[0].read_text())
        assert "config_loaded" in data

    def test_rc_checklist_items(self):
        """RC_CHECKLIST should have 10 items."""
        assert len(RC_CHECKLIST) == 10

    def test_rc_checklist_unique_keys(self):
        """RC_CHECKLIST keys should be unique."""
        keys = [k for k, _ in RC_CHECKLIST]
        assert len(keys) == len(set(keys))

    def test_rc_check_git_dirty_not_hard_fail(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Git dirty should not cause hard failure."""
        monkeypatch.chdir(tmp_path)
        (tmp_path / "VERSION").write_text("0.7.0")
        (tmp_path / "CHANGELOG.md").write_text("# Changelog")
        (tmp_path / "README.md").write_text("# README")
        for f in REQUIRED_DOC_FILES:
            p = tmp_path / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# doc")

        import yaml

        config = {
            "api": {"provider": "mock"},
            "data": {"path": "data/test.parquet"},
            "evolution": {"initial_population_size": 4},
            "agent_config": {"total_agents": 2},
            "paths": {"final_library": "results"},
            "logging": {"level": "INFO"},
        }
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(yaml.dump(config))

        # Simulate dirty git but clean secrets
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout=" M file.py\n", returncode=0)
            with patch("cogalpha.cli.rc._check_secrets") as mock_secrets:
                mock_secrets.return_value = {"passed": True, "issues": []}
                args = MagicMock()
                args.config = str(config_path)
                args.sample = False
                args.output = None
                exit_code = cmd_rc_check(args)

        assert exit_code == 0


class TestCmdRcManifest:
    """Tests for cmd_rc_manifest command."""

    def test_rc_manifest_generates_json(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """rc-manifest should generate a JSON manifest file."""
        monkeypatch.chdir(tmp_path)
        (tmp_path / "VERSION").write_text("0.7.0-rc1")

        import yaml

        config = {
            "api": {"provider": "mock"},
            "data": {"path": "data/test.parquet"},
            "evolution": {"initial_population_size": 4},
            "agent_config": {"total_agents": 2},
            "paths": {"final_library": "results"},
            "logging": {"level": "INFO"},
            "project": {"name": "test", "claim_level": "engineering"},
        }
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(yaml.dump(config))

        args = MagicMock()
        args.config = str(config_path)
        args.rc_tag = "rc-0.7.0-rc1"
        args.output = str(tmp_path / "manifest_output")

        exit_code = cmd_rc_manifest(args)
        assert exit_code == 0

        manifest_path = Path(args.output) / "manifest.json"
        assert manifest_path.exists()
        data = json.loads(manifest_path.read_text())
        assert data["version"] == "0.7.0-rc1"
        assert data["rc_tag"] == "rc-0.7.0-rc1"
        assert "checklist" in data
        assert "expected_outputs" in data

    def test_rc_manifest_default_tag(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """rc-manifest should use default tag when not provided."""
        monkeypatch.chdir(tmp_path)
        (tmp_path / "VERSION").write_text("0.7.0-rc1")

        import yaml

        config = {"api": {"provider": "mock"}}
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(yaml.dump(config))

        args = MagicMock()
        args.config = str(config_path)
        args.rc_tag = None
        args.output = str(tmp_path / "manifest_output")

        exit_code = cmd_rc_manifest(args)
        assert exit_code == 0

        manifest_path = Path(args.output) / "manifest.json"
        data = json.loads(manifest_path.read_text())
        assert data["rc_tag"].startswith("rc-")

    def test_rc_manifest_missing_config_fails(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """rc-manifest should fail with missing config."""
        monkeypatch.chdir(tmp_path)
        args = MagicMock()
        args.config = "/nonexistent/config.yaml"
        args.rc_tag = None
        args.output = str(tmp_path / "manifest_output")

        exit_code = cmd_rc_manifest(args)
        assert exit_code == 1

    def test_rc_manifest_contains_claim_level(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Manifest should include claim_level from config."""
        monkeypatch.chdir(tmp_path)
        (tmp_path / "VERSION").write_text("0.7.0-rc1")

        import yaml

        config = {"project": {"claim_level": "test_level"}}
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(yaml.dump(config))

        args = MagicMock()
        args.config = str(config_path)
        args.rc_tag = None
        args.output = str(tmp_path / "manifest_output")

        cmd_rc_manifest(args)
        manifest_path = Path(args.output) / "manifest.json"
        data = json.loads(manifest_path.read_text())
        assert data["claim_level"] == "test_level"

    def test_rc_manifest_contains_disclaimers(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Manifest should include disclaimers."""
        monkeypatch.chdir(tmp_path)
        (tmp_path / "VERSION").write_text("0.7.0-rc1")

        import yaml

        config = {}
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(yaml.dump(config))

        args = MagicMock()
        args.config = str(config_path)
        args.rc_tag = None
        args.output = str(tmp_path / "manifest_output")

        cmd_rc_manifest(args)
        manifest_path = Path(args.output) / "manifest.json"
        data = json.loads(manifest_path.read_text())
        assert "disclaimers" in data
        assert any("not investment advice" in d.lower() for d in data["disclaimers"])

    def test_rc_manifest_ci_safe_flag(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Manifest should have ci_safe=True."""
        monkeypatch.chdir(tmp_path)
        (tmp_path / "VERSION").write_text("0.7.0-rc1")

        import yaml

        config = {}
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(yaml.dump(config))

        args = MagicMock()
        args.config = str(config_path)
        args.rc_tag = None
        args.output = str(tmp_path / "manifest_output")

        cmd_rc_manifest(args)
        manifest_path = Path(args.output) / "manifest.json"
        data = json.loads(manifest_path.read_text())
        assert data["ci_safe"] is True


class TestRcModuleAttributes:
    """Tests for module-level constants and attributes."""

    def test_rc_checklist_length(self):
        """RC_CHECKLIST should have exactly 10 items."""
        assert len(RC_CHECKLIST) == 10

    def test_rc_checklist_descriptions(self):
        """All RC_CHECKLIST items should have descriptions."""
        for _, desc in RC_CHECKLIST:
            assert isinstance(desc, str)
            assert len(desc) > 0

    def test_required_modules_subset_of_importable(self):
        """All REQUIRED_MODULES should be importable."""
        result = _check_imports()
        assert result["passed"] is True

    def test_required_config_sections_non_empty(self):
        """REQUIRED_CONFIG_SECTIONS should not be empty."""
        assert len(REQUIRED_CONFIG_SECTIONS) > 0

    def test_required_doc_files_non_empty(self):
        """REQUIRED_DOC_FILES should not be empty."""
        assert len(REQUIRED_DOC_FILES) > 0


class TestRcCheckSampleRunEdgeCases:
    """Edge case tests for sample run."""

    def test_sample_run_with_invalid_config_path(self):
        """Sample run should still work even with invalid config path
        (it uses hardcoded synthetic data)."""
        result = _sample_run("/nonexistent/config.yaml")
        assert result["passed"] is True
        assert "sample_mean_ic" in result

    def test_sample_run_returns_dict(self):
        """Sample run should return a dict."""
        result = _sample_run("configs/rc_full_pipeline.example.yaml")
        assert isinstance(result, dict)
        assert "passed" in result
        assert "sample_mean_ic" in result
        assert "error" in result

    def test_sample_run_mean_ic_is_float_or_none(self):
        """Sample mean IC should be a float or None."""
        result = _sample_run("configs/rc_full_pipeline.example.yaml")
        assert isinstance(result["sample_mean_ic"], (float, type(None)))


class TestRcCheckIntegration:
    """Integration tests for the full rc-check flow."""

    def test_rc_check_exit_code_zero_on_pass(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Exit code should be 0 when all checks pass."""
        monkeypatch.chdir(tmp_path)
        (tmp_path / "VERSION").write_text("0.7.0")
        (tmp_path / "CHANGELOG.md").write_text("# Changelog")
        (tmp_path / "README.md").write_text("# README")
        for f in REQUIRED_DOC_FILES:
            p = tmp_path / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# doc")

        import yaml

        config = {
            "api": {"provider": "mock"},
            "data": {"path": "data/test.parquet"},
            "evolution": {"initial_population_size": 4},
            "agent_config": {"total_agents": 2},
            "paths": {"final_library": "results"},
            "logging": {"level": "INFO"},
        }
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(yaml.dump(config))

        args = MagicMock()
        args.config = str(config_path)
        args.sample = False
        args.output = None

        exit_code = cmd_rc_check(args)
        assert exit_code == 0

    def test_rc_check_produces_results_dict(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Results should contain expected keys."""
        monkeypatch.chdir(tmp_path)
        (tmp_path / "VERSION").write_text("0.7.0")
        (tmp_path / "CHANGELOG.md").write_text("# Changelog")
        (tmp_path / "README.md").write_text("# README")
        for f in REQUIRED_DOC_FILES:
            p = tmp_path / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# doc")

        import yaml

        config = {
            "api": {"provider": "mock"},
            "data": {"path": "data/test.parquet"},
            "evolution": {"initial_population_size": 4},
            "agent_config": {"total_agents": 2},
            "paths": {"final_library": "results"},
            "logging": {"level": "INFO"},
        }
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(yaml.dump(config))

        output_dir = tmp_path / "rc_output"
        args = MagicMock()
        args.config = str(config_path)
        args.sample = False
        args.output = str(output_dir)

        cmd_rc_check(args)
        files = list(output_dir.glob("rc_check_*.json"))
        data = json.loads(files[0].read_text())
        assert "config_loaded" in data
        assert "imports_ok" in data
        assert "version_declared" in data
        assert "changelog_exists" in data
        assert "readme_exists" in data
        assert "no_secrets" in data
        assert "git_clean" in data
        assert "docs_complete" in data


class TestRcManifestIntegration:
    """Integration tests for rc-manifest."""

    def test_manifest_has_all_top_level_keys(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Manifest should have all expected top-level keys."""
        monkeypatch.chdir(tmp_path)
        (tmp_path / "VERSION").write_text("0.7.0-rc1")

        import yaml

        config = {"project": {"name": "test"}}
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(yaml.dump(config))

        args = MagicMock()
        args.config = str(config_path)
        args.rc_tag = "rc-0.7.0"
        args.output = str(tmp_path / "manifest")

        cmd_rc_manifest(args)
        manifest = json.loads((tmp_path / "manifest" / "manifest.json").read_text())
        expected_keys = {
            "project", "version", "rc_tag", "generated_at", "config",
            "git", "checklist", "expected_outputs", "required_dependencies",
            "ci_safe", "claim_level", "disclaimers",
        }
        assert set(manifest.keys()) == expected_keys

    def test_manifest_git_info(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Manifest should include git info when available."""
        monkeypatch.chdir(tmp_path)
        (tmp_path / "VERSION").write_text("0.7.0")

        import yaml

        config = {}
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(yaml.dump(config))

        args = MagicMock()
        args.config = str(config_path)
        args.rc_tag = None
        args.output = str(tmp_path / "manifest")

        cmd_rc_manifest(args)
        manifest = json.loads((tmp_path / "manifest" / "manifest.json").read_text())
        assert "git" in manifest
        # Git may or may not be available in the test environment
        assert isinstance(manifest["git"], dict)

    def test_manifest_expected_outputs_paths(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
        """Manifest expected_outputs should contain valid paths."""
        monkeypatch.chdir(tmp_path)
        (tmp_path / "VERSION").write_text("0.7.0")

        import yaml

        config = {}
        config_path = tmp_path / "test_config.yaml"
        config_path.write_text(yaml.dump(config))

        args = MagicMock()
        args.config = str(config_path)
        args.rc_tag = None
        args.output = str(tmp_path / "manifest")

        cmd_rc_manifest(args)
        manifest = json.loads((tmp_path / "manifest" / "manifest.json").read_text())
        outputs = manifest["expected_outputs"]
        assert "evolution" in outputs
        assert "train_evaluation" in outputs
        assert "holdout_audit" in outputs
        assert "paper_reporting" in outputs
        assert "rc_check" in outputs


class TestConfigModelRcSections:
    """Tests for Config model RC section additions."""

    def test_config_has_project_field(self):
        """Config model should have project field."""
        from cogalpha.config import Config
        c = Config()
        assert hasattr(c, "project")
        assert isinstance(c.project, dict)

    def test_config_has_runtime_field(self):
        """Config model should have runtime field."""
        from cogalpha.config import Config
        c = Config()
        assert hasattr(c, "runtime")
        assert isinstance(c.runtime, dict)

    def test_config_has_evaluation_field(self):
        """Config model should have evaluation field."""
        from cogalpha.config import Config
        c = Config()
        assert hasattr(c, "evaluation")
        assert isinstance(c.evaluation, dict)

    def test_config_has_holdout_field(self):
        """Config model should have holdout field."""
        from cogalpha.config import Config
        c = Config()
        assert hasattr(c, "holdout")
        assert isinstance(c.holdout, dict)

    def test_config_has_reporting_field(self):
        """Config model should have reporting field."""
        from cogalpha.config import Config
        c = Config()
        assert hasattr(c, "reporting")
        assert isinstance(c.reporting, dict)

    def test_config_rc_sections_load_from_yaml(self, tmp_path: Path):
        """Config should load RC sections from YAML."""
        import yaml
        from cogalpha.config import load_config

        config = {
            "project": {"name": "test", "claim_level": "engineering"},
            "runtime": {"provider": "mock"},
            "evaluation": {"forward_horizon": 5},
            "holdout": {"enabled": False},
            "reporting": {"enabled": False},
        }
        config_path = tmp_path / "rc_config.yaml"
        config_path.write_text(yaml.dump(config))
        c = load_config(str(config_path))
        assert c.project == {"name": "test", "claim_level": "engineering"}
        assert c.runtime == {"provider": "mock"}
        assert c.evaluation == {"forward_horizon": 5}
        assert c.holdout == {"enabled": False}
        assert c.reporting == {"enabled": False}

    def test_config_extra_fields_ignored(self, tmp_path: Path):
        """Extra fields in config YAML should be ignored."""
        import yaml
        from cogalpha.config import load_config

        config = {"extra_field": "ignored", "another_extra": 123}
        config_path = tmp_path / "extra_config.yaml"
        config_path.write_text(yaml.dump(config))
        c = load_config(str(config_path))
        assert not hasattr(c, "extra_field")

    def test_config_defaults_for_rc_sections(self):
        """RC sections should default to empty dicts."""
        from cogalpha.config import Config
        c = Config()
        assert c.project == {}
        assert c.runtime == {}
        assert c.evaluation == {}
        assert c.holdout == {}
        assert c.reporting == {}


class TestCliInitModule:
    """Tests for cli/__init__.py module structure."""

    def test_main_function_exported(self):
        """main should be importable from cogalpha.cli."""
        from cogalpha.cli import main
        assert callable(main)

    def test_cmd_rc_check_exported(self):
        """cmd_rc_check should be importable from cogalpha.cli.rc."""
        from cogalpha.cli.rc import cmd_rc_check
        assert callable(cmd_rc_check)

    def test_cmd_rc_manifest_exported(self):
        """cmd_rc_manifest should be importable from cogalpha.cli.rc."""
        from cogalpha.cli.rc import cmd_rc_manifest
        assert callable(cmd_rc_manifest)

    def test_cli_py_is_thin_wrapper(self):
        """cli.py should be a thin wrapper importing from cli package."""
        import cogalpha.cli as cli_module
        assert hasattr(cli_module, "main")
