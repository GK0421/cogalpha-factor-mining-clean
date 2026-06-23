"""Experiment manifest dataclass and utilities."""

import json
import hashlib
import os
import uuid
from dataclasses import dataclass, asdict
from typing import Any


@dataclass
class ExperimentManifest:
    """Immutable-style manifest describing a single experiment run."""

    run_id: str
    git_commit: str
    branch: str
    timestamp: str
    config_hash: str
    data_hash: str
    train_start: str
    train_end: str
    test_start: str
    test_end: str
    provider: str
    model: str
    random_seed: int
    factor_count_requested: int
    factor_count_generated: int
    factor_count_passed_quality: int
    factor_count_passed_leakage: int
    evaluator_version: str
    notes: str


def _redact_api_keys(obj: Any) -> Any:
    """Recursively scan a dict/list and redact any api_key values."""
    if isinstance(obj, dict):
        return {
            k: "***REDACTED***" if "api_key" in k.lower() else _redact_api_keys(v)
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [_redact_api_keys(item) for item in obj]
    return obj


def compute_config_hash(config: dict) -> str:
    """Compute a stable SHA-256 hash of a config dict."""
    canonical = json.dumps(config, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def compute_data_hash(data_path: str) -> str:
    """Compute a hash based on the file path and its last modification time."""
    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Data file not found: {data_path}")
    mtime = os.path.getmtime(data_path)
    raw = f"{data_path}|{mtime}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def generate_run_id() -> str:
    """Generate a short run identifier (12 hex chars)."""
    return uuid.uuid4().hex[:12]


def save(manifest: ExperimentManifest, path: str) -> None:
    """Save a manifest to a JSON file, ensuring no API keys are present."""
    data = asdict(manifest)
    data = _redact_api_keys(data)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load(path: str) -> ExperimentManifest:
    """Load a manifest from a JSON file."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return ExperimentManifest(**data)
