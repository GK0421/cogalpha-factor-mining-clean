"""FrozenFactorLibrary: immutable, hash-verified factor library for holdout audit.

Loaded once before audit.  Never modified during audit.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cogalpha.factors.object import FactorObject


@dataclass
class FrozenFactorLibrary:
    """Immutable collection of factors for holdout audit.

    Attributes:
        factors: List of FactorObject instances.
        frozen: True once loaded; prevents mutation.
        library_hash: Deterministic SHA-256 hash of the canonical factor representation.
        source_path: Path to the original JSON/JSONL file.
    """

    factors: list[FactorObject] = field(default_factory=list)
    frozen: bool = False
    library_hash: str = ""
    source_path: str = ""

    def __post_init__(self):
        if self.factors:
            self.frozen = True
            self._guard_all()
        if not self.library_hash:
            # Use object.__setattr__ to bypass frozen check during init
            object.__setattr__(self, "library_hash", self._compute_hash())

    @classmethod
    def from_json(cls, path: str | Path) -> "FrozenFactorLibrary":
        """Load from a JSON file containing a list of factor dicts."""
        path = Path(path)
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError(f"Expected JSON list of factor dicts, got {type(data).__name__}")
        factors = [FactorObject.from_dict(item) for item in data]
        lib = cls(factors=factors, frozen=True, source_path=str(path))
        object.__setattr__(lib, "library_hash", lib._compute_hash())
        return lib

    @classmethod
    def from_jsonl(cls, path: str | Path) -> "FrozenFactorLibrary":
        """Load from a JSONL file (one JSON dict per line)."""
        path = Path(path)
        factors = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                data = json.loads(line)
                factors.append(FactorObject.from_dict(data))
        lib = cls(factors=factors, frozen=True, source_path=str(path))
        object.__setattr__(lib, "library_hash", lib._compute_hash())
        return lib

    def _compute_hash(self) -> str:
        """Deterministic SHA-256 over canonical JSON of sorted factor dicts."""
        if not self.factors:
            return hashlib.sha256(b"").hexdigest()[:32]
        canonical = []
        for f in self.factors:
            d = f.to_dict()
            # Sort keys for determinism
            canonical.append(json.dumps(d, sort_keys=True, ensure_ascii=True))
        canonical.sort()
        payload = "\n".join(canonical).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()[:32]

    def verify_hash(self, expected_hash: str) -> bool:
        """Return True if current library_hash matches expected."""
        return self.library_hash == expected_hash

    def _guard(self, factor: FactorObject) -> None:
        """Freeze a single factor by blocking writes to sensitive fields."""
        # Prevent modification of raw_code, train_metrics, rank_score, generation, parent_ids
        for attr in ("raw_code", "train_metrics", "rank_score", "generation", "parent_ids"):
            object.__setattr__(factor, f"_{attr}_frozen", True)

    def _guard_all(self) -> None:
        for f in self.factors:
            self._guard(f)

    def __setattr__(self, name: str, value: Any) -> None:
        if name == "factors" and getattr(self, "frozen", False):
            raise RuntimeError("FrozenFactorLibrary.factors is immutable after loading.")
        if name == "library_hash" and getattr(self, "frozen", False) and getattr(self, "library_hash", ""):
            raise RuntimeError("FrozenFactorLibrary.library_hash is immutable after loading.")
        super().__setattr__(name, value)

    def to_dict(self) -> dict[str, Any]:
        return {
            "library_hash": self.library_hash,
            "factor_count": len(self.factors),
            "source_path": self.source_path,
            "frozen": self.frozen,
        }

    def __len__(self) -> int:
        return len(self.factors)

    def __getitem__(self, index: int) -> FactorObject:
        return self.factors[index]

    def __iter__(self):
        return iter(self.factors)
