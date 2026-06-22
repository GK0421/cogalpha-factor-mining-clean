"""Cached LLM provider wrapper."""

import logging

from .base import BaseLLMProvider
from ..experiments.cache import ResponseCache

logger = logging.getLogger(__name__)


class CachedLLMProvider(BaseLLMProvider):
    """Transparent caching wrapper around any BaseLLMProvider."""

    def __init__(self, provider: BaseLLMProvider, cache: ResponseCache) -> None:
        self._provider = provider
        self._cache = cache

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        timeout: int = 60,
    ) -> str:
        """Generate text, checking the cache first."""
        cached = self._cache.get(prompt, self._provider.model, temperature, 0)
        if cached is not None:
            logger.info("[CACHE] HIT for model=%s temp=%s", self._provider.model, temperature)
            return cached

        response = await self._provider.generate(
            prompt=prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
        )
        self._cache.set(prompt, self._provider.model, temperature, 0, response)
        return response

    def generate_sync(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        timeout: int = 60,
    ) -> str:
        """Generate text synchronously, checking the cache first."""
        cached = self._cache.get(prompt, self._provider.model, temperature, 0)
        if cached is not None:
            logger.info("[CACHE] HIT for model=%s temp=%s", self._provider.model, temperature)
            return cached

        response = self._provider.generate_sync(
            prompt=prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
        )
        self._cache.set(prompt, self._provider.model, temperature, 0, response)
        return response
