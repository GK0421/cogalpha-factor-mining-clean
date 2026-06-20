"""Tests for elite pool management.

All tests verify that:
- Elite selection uses train metrics only.
- Test metrics are never used.
- Leakage factors are excluded.
"""

import json
import os
import tempfile

import pytest
from cogalpha.factors.object import FactorObject
from cogalpha.evolution.elite_pool import ElitePool, ElitePoolConfig


def _make_factor(factor_id, ic=0.0, rankic=0.0, generation=0,
                 code_hash=None, similarity_group=-1,
                 leakage="pending", status="valid"):
    f = FactorObject(
        factor_id=factor_id,
        agent_id="a1",
        mode="test",
        raw_response="r",
        raw_code=f"def {factor_id}(): pass",
        leakage_status=leakage,
        status=status,
        generation=generation,
        similarity_group=similarity_group,
    )
    if code_hash:
        f.code_hash = code_hash
    f.train_metrics = {"ic": ic, "rankic": rankic}
    f.test_metrics = {"ic": 0.99, "rankic": 0.99}  # Should never be read
    return f


class TestElitePool:
    """Test ElitePool operations."""

    def test_top_k_retention(self):
        pool = ElitePool(top_k=3)
        candidates = [
            _make_factor("f1", ic=0.30),
            _make_factor("f2", ic=0.20),
            _make_factor("f3", ic=0.10),
            _make_factor("f4", ic=0.05),
        ]
        pool.update(candidates)
        elites = pool.get_elites()
        assert len(elites) == 3
        assert elites[0].factor_id == "f1"
        assert elites[1].factor_id == "f2"
        assert elites[2].factor_id == "f3"

    def test_cross_generation_update(self):
        pool = ElitePool(top_k=3)
        gen0 = [
            _make_factor("f0_a", ic=0.30, generation=0),
            _make_factor("f0_b", ic=0.20, generation=0),
        ]
        pool.update(gen0)
        gen1 = [
            _make_factor("f1_a", ic=0.35, generation=1),
        ]
        pool.update(gen1)
        elites = pool.get_elites()
        assert len(elites) == 3
        ids = [e.factor_id for e in elites]
        assert "f0_a" in ids
        assert "f0_b" in ids
        assert "f1_a" in ids

    def test_code_hash_dedup(self):
        pool = ElitePool(top_k=3)
        candidates = [
            _make_factor("f1", ic=0.30, code_hash="abc123"),
            _make_factor("f2", ic=0.20, code_hash="abc123"),  # same hash
        ]
        pool.update(candidates)
        elites = pool.get_elites()
        assert len(elites) == 1
        assert elites[0].factor_id == "f1"  # higher score kept

    def test_similarity_group_dedup(self):
        pool = ElitePool(top_k=3)
        candidates = [
            _make_factor("f1", ic=0.30, similarity_group=1),
            _make_factor("f2", ic=0.20, similarity_group=1),  # same group
        ]
        pool.update(candidates)
        elites = pool.get_elites()
        assert len(elites) == 1
        assert elites[0].factor_id == "f1"

    def test_leakage_factor_rejected(self):
        pool = ElitePool(top_k=3)
        candidates = [
            _make_factor("f_good", ic=0.20),
            _make_factor("f_bad", ic=0.50, leakage="failed"),
        ]
        pool.update(candidates)
        elites = pool.get_elites()
        assert len(elites) == 1
        assert elites[0].factor_id == "f_good"

    def test_save_and_load_json(self):
        pool = ElitePool(top_k=3)
        candidates = [
            _make_factor("f1", ic=0.30),
            _make_factor("f2", ic=0.20),
        ]
        pool.update(candidates)
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "elite_pool.json")
            pool.save_json(path)
            loaded = ElitePool.load_json(path)
            assert len(loaded.get_elites()) == 2
            ids = [e.factor_id for e in loaded.get_elites()]
            assert "f1" in ids
            assert "f2" in ids

    def test_markdown_contains_train_only_note(self):
        pool = ElitePool(top_k=2)
        candidates = [
            _make_factor("f1", ic=0.30),
        ]
        pool.update(candidates)
        md = pool.to_markdown()
        assert "train metrics only" in md
        assert "Test" in md or "test" in md.lower()

    def test_invalid_status_rejected(self):
        pool = ElitePool(top_k=3)
        candidates = [
            _make_factor("f_valid", ic=0.20, status="valid"),
            _make_factor("f_invalid", ic=0.50, status="invalid"),
        ]
        pool.update(candidates)
        elites = pool.get_elites()
        assert len(elites) == 1
        assert elites[0].factor_id == "f_valid"

    def test_empty_update(self):
        pool = ElitePool(top_k=3)
        pool.update([])
        assert pool.get_elites() == []

    def test_from_config(self):
        config = ElitePoolConfig(top_k=2)
        pool = ElitePool.from_config(config)
        assert pool.top_k == 2
