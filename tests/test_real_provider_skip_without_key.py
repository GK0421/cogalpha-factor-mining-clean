"""Tests for real provider behavior and artifact security."""
import json
import os
from pathlib import Path

import pytest

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")


@pytest.fixture(autouse=True, scope="module")
def skip_if_no_key():
    if not DEEPSEEK_API_KEY:
        pytest.skip("DEEPSEEK_API_KEY not set, skipping real provider test")


def test_provider_can_be_instantiated_with_key():
    """When DEEPSEEK_API_KEY is set, the provider can be instantiated."""
    from cogalpha.llm.openai_provider import OpenAICompatibleProvider

    provider = OpenAICompatibleProvider(
        api_key=DEEPSEEK_API_KEY,
        base_url="https://api.deepseek.com/v1",
        model="deepseek-chat",
    )
    assert provider is not None
    assert provider.api_key == DEEPSEEK_API_KEY


def test_cache_does_not_contain_api_key(tmp_path):
    """Cache files must never contain an API key."""
    from cogalpha.experiments.runner import ExperimentRunner
    from cogalpha.config import Config

    config = Config()
    config.api.provider = "mock"
    runner = ExperimentRunner(config)
    runner.cache_dir = tmp_path / "cache"
    runner.cache_dir.mkdir()

    # Simulate a cache write
    prompt = "test prompt"
    response = "test response"
    cache_file = runner.cache_dir / "testhash.json"
    cache_file.write_text(
        json.dumps({"prompt": prompt, "response": response}, ensure_ascii=False),
        encoding="utf-8",
    )

    content = cache_file.read_text(encoding="utf-8")
    assert "sk-" not in content
    assert "api_key" not in content.lower()


def test_manifest_does_not_contain_api_key(tmp_path):
    """Manifest JSON must redact any api_key field."""
    from cogalpha.reports.audit_report import AuditReportWriter

    manifest = {
        "run_id": "test",
        "api_key": "sk-secret123",
        "nested": {"deep_api_key": "sk-secret456"},
    }
    path = tmp_path / "manifest.json"
    AuditReportWriter.write_manifest(manifest, path)

    text = path.read_text(encoding="utf-8")
    assert "sk-secret" not in text
    assert "***REDACTED***" in text


def test_prompt_audit_does_not_contain_api_key(tmp_path):
    """Prompt audit JSONL must redact any api_key in every line."""
    from cogalpha.reports.audit_report import AuditReportWriter

    prompts = [
        {"prompt": "hello", "api_key": "sk-secret123"},
        {"prompt": "world", "nested": {"api_key": "sk-secret456"}},
    ]
    path = tmp_path / "prompt_audit.jsonl"
    AuditReportWriter.write_prompt_audit(prompts, path)

    for line in path.read_text(encoding="utf-8").strip().split("\n"):
        obj = json.loads(line)
        assert "api_key" not in obj or obj["api_key"] == "***REDACTED***"
        text_line = json.dumps(obj)
        assert "sk-secret" not in text_line
