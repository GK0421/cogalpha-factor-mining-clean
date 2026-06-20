"""End-to-end test: holdout no-feedback flow.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import pandas as pd
import numpy as np

from cogalpha.holdout.holdout_contract import HoldoutContract
from cogalpha.holdout.frozen_factor_library import FrozenFactorLibrary
from cogalpha.holdout.holdout_evaluator import HoldoutEvaluator, HoldoutEvaluatorConfig
from cogalpha.holdout.holdout_audit import HoldoutAudit
from cogalpha.holdout.contamination_guard import ContaminationGuard
from cogalpha.factors.object import FactorObject
from tests.synthetic_data import make_synthetic_panel


class TestHoldoutNoFeedbackEndToEnd:
    def _make_library(self):
        f1 = FactorObject(
            factor_id="momentum",
            agent_id="test",
            mode="train",
            raw_response="",
            raw_code="def factor(df):\n    return df.groupby('symbol')['close'].pct_change()",
        )
        f2 = FactorObject(
            factor_id="price",
            agent_id="test",
            mode="train",
            raw_response="",
            raw_code="df['close']",
        )
        return FrozenFactorLibrary(factors=[f1, f2])

    def test_full_flow(self, tmp_path):
        panel = make_synthetic_panel(n_dates=60, n_symbols=30)
        contract = HoldoutContract(
            train_start="2019-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash="placeholder",
        )
        library = self._make_library()
        # Update contract hash to match library
        contract = HoldoutContract(
            train_start="2019-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash=library.library_hash,
        )

        config = HoldoutEvaluatorConfig()
        audit = HoldoutAudit(
            panel_data=panel,
            contract=contract,
            config=config,
            output_root=str(tmp_path / "holdout_audit"),
        )
        summary = audit.run(library)

        assert summary["audit_run_id"] is not None
        assert summary["valid_count"] >= 0
        assert summary["contamination_guard_passed"] is True
        assert summary["library_hash_before"] == summary["library_hash_after"]
        assert Path(summary["report_path"]).exists()

    def test_library_hash_unchanged(self, tmp_path):
        panel = make_synthetic_panel(n_dates=60, n_symbols=30)
        library = self._make_library()
        contract = HoldoutContract(
            train_start="2019-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash=library.library_hash,
        )
        hash_before = library.library_hash
        audit = HoldoutAudit(
            panel_data=panel,
            contract=contract,
            output_root=str(tmp_path / "holdout_audit"),
        )
        audit.run(library)
        assert library.library_hash == hash_before

    def test_no_evolution_checkpoint_created(self, tmp_path):
        panel = make_synthetic_panel(n_dates=60, n_symbols=30)
        library = self._make_library()
        contract = HoldoutContract(
            train_start="2019-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash=library.library_hash,
        )
        audit = HoldoutAudit(
            panel_data=panel,
            contract=contract,
            output_root=str(tmp_path / "holdout_audit"),
        )
        audit.run(library)
        # No evolution checkpoint should be created
        assert not list(tmp_path.rglob("checkpoint*"))

    def test_no_ranking_reads_holdout(self, tmp_path):
        # This is a design check: holdout metrics are not in ranking source
        panel = make_synthetic_panel(n_dates=60, n_symbols=30)
        library = self._make_library()
        contract = HoldoutContract(
            train_start="2019-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash=library.library_hash,
        )
        audit = HoldoutAudit(
            panel_data=panel,
            contract=contract,
            output_root=str(tmp_path / "holdout_audit"),
        )
        audit.run(library)
        # Verify no holdout metrics leaked into ranking logic by checking source files
        import cogalpha.factors.ranking as ranking_module
        source = Path(ranking_module.__file__).read_text(encoding="utf-8")
        assert "holdout" not in source.lower()

    def test_no_elite_pool_reads_holdout(self, tmp_path):
        import cogalpha.evolution.elite_pool as elite_module
        source = Path(elite_module.__file__).read_text(encoding="utf-8")
        assert "holdout" not in source.lower() or "holdout" not in source.lower()

    def test_no_parent_selector_reads_holdout(self, tmp_path):
        import cogalpha.evolution.parent_selector as parent_module
        source = Path(parent_module.__file__).read_text(encoding="utf-8")
        assert "holdout" not in source.lower()

    def test_output_no_train_metrics(self, tmp_path):
        panel = make_synthetic_panel(n_dates=60, n_symbols=30)
        library = self._make_library()
        contract = HoldoutContract(
            train_start="2019-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash=library.library_hash,
        )
        audit = HoldoutAudit(
            panel_data=panel,
            contract=contract,
            output_root=str(tmp_path / "holdout_audit"),
        )
        summary = audit.run(library)
        metrics_path = Path(summary["output_dir"]) / "holdout_metrics.csv"
        if metrics_path.exists():
            df = pd.read_csv(metrics_path)
            for col in df.columns:
                assert not col.startswith("train_"), f"Found train_ column in output: {col}"
                assert not col.startswith("test_"), f"Found test_ column in output: {col}"

    def test_output_no_api_key(self, tmp_path):
        panel = make_synthetic_panel(n_dates=60, n_symbols=30)
        library = self._make_library()
        contract = HoldoutContract(
            train_start="2019-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash=library.library_hash,
        )
        audit = HoldoutAudit(
            panel_data=panel,
            contract=contract,
            output_root=str(tmp_path / "holdout_audit"),
        )
        summary = audit.run(library)
        report_path = Path(summary["report_path"])
        content = report_path.read_text(encoding="utf-8")
        assert "DEEPSEEK" not in content.upper()
        assert "api_key" not in content.lower()

    def test_holdout_report_generated(self, tmp_path):
        panel = make_synthetic_panel(n_dates=60, n_symbols=30)
        library = self._make_library()
        contract = HoldoutContract(
            train_start="2019-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash=library.library_hash,
        )
        audit = HoldoutAudit(
            panel_data=panel,
            contract=contract,
            output_root=str(tmp_path / "holdout_audit"),
        )
        summary = audit.run(library)
        assert Path(summary["report_path"]).exists()
        content = Path(summary["report_path"]).read_text(encoding="utf-8")
        assert "Holdout Audit Report" in content

    def test_contamination_guard_passed(self, tmp_path):
        panel = make_synthetic_panel(n_dates=60, n_symbols=30)
        library = self._make_library()
        contract = HoldoutContract(
            train_start="2019-01-01",
            train_end="2019-12-31",
            holdout_start="2020-01-01",
            holdout_end="2020-12-31",
            factor_library_hash=library.library_hash,
        )
        audit = HoldoutAudit(
            panel_data=panel,
            contract=contract,
            output_root=str(tmp_path / "holdout_audit"),
        )
        summary = audit.run(library)
        assert summary["contamination_guard_passed"] is True
        assert summary["contamination_guard_violations"] == []
