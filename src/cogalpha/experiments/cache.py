"""Response caching for LLM calls."""

import hashlib
import json
import os
import time
from typing import Optional


class ResponseCache:
    """Disk-based cache for LLM responses keyed by prompt + model parameters."""

    def __init__(self, cache_dir: str = "./results/cache/") -> None:
        self.cache_dir = cache_dir
        os.makedirs(self.cache_dir, exist_ok=True)

    def _make_key(
        self,
        prompt: str,
        model: str,
        temperature: float,
        seed: int,
    ) -> str:
        """Create a deterministic cache key from the request parameters."""
        combined = f"{prompt}|{model}|{temperature}|{seed}"
        return hashlib.sha256(combined.encode("utf-8")).hexdigest()

    def _cache_path(self, key: str) -> str:
        return os.path.join(self.cache_dir, f"{key}.json")

    def get(
        self,
        prompt: str,
        model: str,
        temperature: float,
        seed: int,
    ) -> Optional[str]:
        """Retrieve a cached response if it exists, otherwise None."""
        key = self._make_key(prompt, model, temperature, seed)
        path = self._cache_path(key)
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data["response"]

    def set(
        self,
        prompt: str,
        model: str,
        temperature: float,
        seed: int,
        response: str,
    ) -> None:
        """Store a response in the cache."""
        key = self._make_key(prompt, model, temperature, seed)
        path = self._cache_path(key)
        entry = {
            "prompt_hash": key,
            "model": model,
            "temperature": temperature,
            "seed": seed,
            "response": response,
            "timestamp": time.time(),
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(entry, f, indent=2, ensure_ascii=False)

    def clear(self) -> None:
        """Remove all cache files from the cache directory."""
        if not os.path.exists(self.cache_dir):
            return
        for fname in os.listdir(self.cache_dir):
            if fname.endswith(".json"):
                os.remove(os.path.join(self.cache_dir, fname))
