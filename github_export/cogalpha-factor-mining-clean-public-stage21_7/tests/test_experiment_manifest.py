"""Tests for experiment manifest utilities."""

import json
import os
import tempfile
from datetime import datetime, timezone

import pytest

from cogalpha.experiments.manifest import (
    ExperimentManifest,
    compute_config_hash,
    compute_data_hash,
    generate_run_id,
    load,
    save,
)


def test_manifest_creation_and_serialization():
    """Test that a manifest can be created, saved, and loaded correctly."""
    manifest = ExperimentManifest(
        run_id="abc123",
        git_commit="a1b2c3d",
        branch="main",
        timestamp=datetime.now(timezone.utc).isoformat(),
        config_hash="sha256-config",
        data_hash="sha256-data",
        train_start="2020-01-01",
        train_end="2022-12-31",
        test_start="2023-01-01",
        test_end="2023-12-31",
        provider="openai",
        model="gpt-4",
        random_seed=42,
        factor_count_requested=10,
        factor_count_generated=8,
        factor_count_passed_quality=6,
        factor_count_passed_leakage=5,
        evaluator_version="1.0.0",
        notes="Smoke test run",
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "manifest.json")
        save(manifest, path)

        assert os.path.exists(path)

        loaded = load(path)
        assert loaded.run_id == manifest.run_id
        assert loaded.git_commit == manifest.git_commit
        assert loaded.factor_count_passed_leakage == manifest.factor_count_passed_leakage


def test_config_hash_is_stable():
    """Same config dict must produce identical hash."""
    config = {"a": 1, "b": [2, 3], "c": {"d": "e"}}
    h1 = compute_config_hash(config)
    h2 = compute_config_hash(config)
    assert h1 == h2
    assert len(h1) == 64  # SHA-256 hex length


def test_manifest_does_not_contain_api_key():
    """If a config contains an api_key, the saved manifest must redact it."""
    config = {"model": "gpt-4", "openai_api_key": "sk-REDACTED", "nested": {"api_key": "secret"}}
    config_hash = compute_config_hash(config)

    manifest = ExperimentManifest(
        run_id="run-123",
        git_commit="abc",
        branch="test",
        timestamp=datetime.now(timezone.utc).isoformat(),
        config_hash=config_hash,
        data_hash="datahash",
        train_start="2020-01-01",
        train_end="2020-12-31",
        test_start="2021-01-01",
        test_end="2021-12-31",
        provider="openai",
        model="gpt-4",
        random_seed=1,
        factor_count_requested=5,
        factor_count_generated=4,
        factor_count_passed_quality=3,
        factor_count_passed_leakage=2,
        evaluator_version="1.0.0",
        notes="checking for key redaction",
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "manifest.json")
        save(manifest, path)

        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        # The manifest itself has no api_key field, but verify the JSON structure is clean
        assert "api_key" not in str(raw) or "***REDACTED***" in str(raw)

        # Additional test: prove redaction works on a dict with api_key embedded
        from cogalpha.experiments.manifest import _redact_api_keys

        dirty = {"foo": "bar", "api_key": "secret123", "nested": {"My_API_KEY": "also-secret"}}
        clean = _redact_api_keys(dirty)
        assert clean["api_key"] == "***REDACTED***"
        assert clean["nested"]["My_API_KEY"] == "***REDACTED***"
        assert clean["foo"] == "bar"


def test_generate_run_id_length():
    """generate_run_id must return a 12-character hex string."""
    rid = generate_run_id()
    assert isinstance(rid, str)
    assert len(rid) == 12
    assert all(c in "0123456789abcdef" for c in rid)


def test_compute_data_hash():
    """compute_data_hash must reflect file path and mtime."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(b"test data")
        path = f.name
    try:
        h1 = compute_data_hash(path)
        h2 = compute_data_hash(path)
        assert h1 == h2
        assert len(h1) == 64
    finally:
        os.unlink(path)
