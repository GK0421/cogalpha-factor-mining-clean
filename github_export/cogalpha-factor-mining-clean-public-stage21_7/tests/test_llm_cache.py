"""Tests for ResponseCache and CachedLLMProvider."""

import json
import os
import tempfile
from unittest.mock import MagicMock

import pytest

from cogalpha.experiments.cache import ResponseCache
from cogalpha.llm.cache_provider import CachedLLMProvider
from cogalpha.llm.base import BaseLLMProvider


class FakeProvider(BaseLLMProvider):
    """Fake LLM provider for testing."""

    def __init__(self, model: str = "fake-model"):
        self.model = model
        self.call_count = 0

    async def generate(self, prompt, temperature=0.7, max_tokens=2048, timeout=60):
        self.call_count += 1
        return f"async:{prompt}"

    def generate_sync(self, prompt, temperature=0.7, max_tokens=2048, timeout=60):
        self.call_count += 1
        return f"sync:{prompt}"


class TestResponseCache:
    def test_key_generation_is_stable(self):
        cache = ResponseCache(cache_dir=tempfile.mkdtemp())
        k1 = cache._make_key("hello", "m", 0.5, 42)
        k2 = cache._make_key("hello", "m", 0.5, 42)
        assert k1 == k2
        assert len(k1) == 64

    def test_get_set_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = ResponseCache(cache_dir=tmpdir)
            assert cache.get("p1", "m1", 0.7, 0) is None

            cache.set("p1", "m1", 0.7, 0, "response-text")
            assert cache.get("p1", "m1", 0.7, 0) == "response-text"

            # Different parameters => miss
            assert cache.get("p1", "m1", 0.8, 0) is None

    def test_cache_file_does_not_contain_api_key(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = ResponseCache(cache_dir=tmpdir)
            # Prompt should never contain api_key, but even if it does, verify it isn't stored
            cache.set("some prompt", "m", 0.7, 0, "response")

            for fname in os.listdir(tmpdir):
                with open(os.path.join(tmpdir, fname), "r", encoding="utf-8") as f:
                    data = json.load(f)
                assert "prompt" not in data
                assert "api_key" not in str(data)
                assert "prompt_hash" in data
                assert "response" in data


class TestCachedLLMProvider:
    def test_returns_cached_on_second_call(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = ResponseCache(cache_dir=tmpdir)
            fake = FakeProvider()
            provider = CachedLLMProvider(fake, cache)

            r1 = provider.generate_sync("hello", 0.7, 128, 10)
            assert r1 == "sync:hello"
            assert fake.call_count == 1

            r2 = provider.generate_sync("hello", 0.7, 128, 10)
            assert r2 == "sync:hello"
            assert fake.call_count == 1  # no new underlying call

    def test_calls_underlying_on_cache_miss(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = ResponseCache(cache_dir=tmpdir)
            fake = FakeProvider()
            provider = CachedLLMProvider(fake, cache)

            r = provider.generate_sync("miss", 0.5, 128, 10)
            assert r == "sync:miss"
            assert fake.call_count == 1

            # Verify it was cached
            assert cache.get("miss", fake.model, 0.5, 0) == "sync:miss"
