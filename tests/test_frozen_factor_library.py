"""Tests for FrozenFactorLibrary.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from cogalpha.holdout.frozen_factor_library import FrozenFactorLibrary
from cogalpha.factors.object import FactorObject


class TestFrozenFactorLibrary:
    def _make_factor(self, factor_id: str = "f1") -> FactorObject:
        return FactorObject(
            factor_id=factor_id,
            agent_id="test",
            mode="train",
            raw_response="",
            raw_code="df['close']",
            train_metrics={"ic": 0.05},
            rank_score=0.5,
            generation=1,
            parent_ids=["p1"],
        )

    def test_empty_library(self):
        lib = FrozenFactorLibrary()
        assert lib.frozen is False
        assert len(lib) == 0
        assert lib.library_hash != ""

    def test_library_with_factors(self):
        f1 = self._make_factor("f1")
        f2 = self._make_factor("f2")
        lib = FrozenFactorLibrary(factors=[f1, f2])
        assert lib.frozen is True
        assert len(lib) == 2
        assert lib.library_hash != ""

    def test_immutable_factors_after_load(self):
        f1 = self._make_factor("f1")
        lib = FrozenFactorLibrary(factors=[f1])
        with pytest.raises(RuntimeError, match="immutable"):
            lib.factors = []

    def test_immutable_hash_after_load(self):
        f1 = self._make_factor("f1")
        lib = FrozenFactorLibrary(factors=[f1])
        with pytest.raises(RuntimeError, match="immutable"):
            lib.library_hash = "new_hash"

    def test_verify_hash(self):
        f1 = self._make_factor("f1")
        lib = FrozenFactorLibrary(factors=[f1])
        assert lib.verify_hash(lib.library_hash) is True
        assert lib.verify_hash("wrong_hash") is False

    def test_from_json(self, tmp_path):
        f1 = self._make_factor("f1")
        f2 = self._make_factor("f2")
        data = [f1.to_dict(), f2.to_dict()]
        path = tmp_path / "factors.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        lib = FrozenFactorLibrary.from_json(path)
        assert len(lib) == 2
        assert lib.frozen is True
        assert lib.library_hash != ""
        assert lib.source_path == str(path)

    def test_from_json_invalid_type(self, tmp_path):
        path = tmp_path / "invalid.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"not": "a list"}, f)
        with pytest.raises(ValueError, match="Expected JSON list"):
            FrozenFactorLibrary.from_json(path)

    def test_from_jsonl(self, tmp_path):
        f1 = self._make_factor("f1")
        f2 = self._make_factor("f2")
        path = tmp_path / "factors.jsonl"
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(f1.to_dict()) + "\n")
            f.write(json.dumps(f2.to_dict()) + "\n")
        lib = FrozenFactorLibrary.from_jsonl(path)
        assert len(lib) == 2
        assert lib.frozen is True
        assert lib.source_path == str(path)

    def test_from_jsonl_skips_empty_lines(self, tmp_path):
        f1 = self._make_factor("f1")
        path = tmp_path / "factors.jsonl"
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n")
            f.write(json.dumps(f1.to_dict()) + "\n")
            f.write("\n")
        lib = FrozenFactorLibrary.from_jsonl(path)
        assert len(lib) == 1

    def test_getitem(self):
        f1 = self._make_factor("f1")
        f2 = self._make_factor("f2")
        lib = FrozenFactorLibrary(factors=[f1, f2])
        assert lib[0].factor_id == "f1"
        assert lib[1].factor_id == "f2"

    def test_iteration(self):
        f1 = self._make_factor("f1")
        f2 = self._make_factor("f2")
        lib = FrozenFactorLibrary(factors=[f1, f2])
        ids = [f.factor_id for f in lib]
        assert ids == ["f1", "f2"]

    def test_deterministic_hash(self):
        f1 = self._make_factor("f1")
        f2 = self._make_factor("f2")
        lib1 = FrozenFactorLibrary(factors=[f1, f2])
        lib2 = FrozenFactorLibrary(factors=[f1, f2])
        assert lib1.library_hash == lib2.library_hash

    def test_hash_changes_with_content(self):
        f1 = self._make_factor("f1")
        f2 = self._make_factor("f2")
        lib1 = FrozenFactorLibrary(factors=[f1, f2])
        f3 = self._make_factor("f3")
        lib2 = FrozenFactorLibrary(factors=[f1, f3])
        assert lib1.library_hash != lib2.library_hash

    def test_to_dict(self):
        f1 = self._make_factor("f1")
        lib = FrozenFactorLibrary(factors=[f1])
        d = lib.to_dict()
        assert d["factor_count"] == 1
        assert d["frozen"] is True
        assert "library_hash" in d
