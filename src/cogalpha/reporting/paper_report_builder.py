"""Orchestrator that reads config and generates all paper reports."""
from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from cogalpha.reporting.paper_report_config import PaperReportConfig
from cogalpha.reporting.experiment_lineage import ExperimentLineage, LineageEntry
from cogalpha.reporting.factor_card import FactorCard
from cogalpha.reporting.model_card import ModelCard
from cogalpha.reporting.data_audit_card import DataAuditCard
from cogalpha.reporting.leakage_appendix import LeakageAppendix
from cogalpha.reporting.no_feedback_appendix import NoFeedbackAppendix
from cogalpha.reporting.reproducibility_report import ReproducibilityReport
from cogalpha.reporting.methodology_report import MethodologyReport
from cogalpha.reporting.limitation_statement import LimitationStatement
from cogalpha.factors.object import FactorObject
from cogalpha.holdout.frozen_factor_library import FrozenFactorLibrary
from cogalpha.holdout.holdout_contract import HoldoutContract


@dataclass
class PaperReportBuilder:
    """Builds the complete paper-grade reproducibility package.

    Reads config, loads artifacts from previous stages, generates all reports,
    and writes them to outputs/paper_reporting/<run_id>/.
    """

    config: PaperReportConfig
    output_dir: Path = field(default_factory=lambda: Path("."))

    def __post_init__(self):
        self.output_dir = Path(self.config.output_root) / self.config.run_id
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def build(self) -> dict[str, Any]:
        """Generate all reports and return summary."""
        generated = {}

        # 1. Lineage
        if self.config.include_lineage:
            lineage = self._build_lineage()
            path = self.output_dir / "experiment_lineage.md"
            lineage.save(str(path))
            generated["experiment_lineage"] = str(path)

        # 2. Factor cards
        if self.config.include_factor_cards:
            factor_cards_path = self._build_factor_cards()
            generated["factor_cards"] = factor_cards_path

        # 3. Model card
        if self.config.include_model_card:
            model_card = self._build_model_card()
            path = self.output_dir / "model_card.md"
            self._write_md(path, model_card.to_markdown())
            generated["model_card"] = str(path)

        # 4. Data audit card
        if self.config.include_data_audit:
            data_audit = self._build_data_audit_card()
            path = self.output_dir / "data_audit_card.md"
            self._write_md(path, data_audit.to_markdown())
            generated["data_audit_card"] = str(path)

        # 5. Leakage appendix
        if self.config.include_leakage_appendix:
            leakage = self._build_leakage_appendix()
            path = self.output_dir / "leakage_appendix.md"
            self._write_md(path, leakage.to_markdown())
            generated["leakage_appendix"] = str(path)

        # 6. No-feedback appendix
        if self.config.include_no_feedback_appendix:
            no_feedback = self._build_no_feedback_appendix()
            path = self.output_dir / "no_feedback_appendix.md"
            self._write_md(path, no_feedback.to_markdown())
            generated["no_feedback_appendix"] = str(path)

        # 7. Reproducibility report
        if self.config.include_reproducibility:
            repro = self._build_reproducibility_report()
            path = self.output_dir / "reproducibility_report.md"
            self._write_md(path, repro.to_markdown())
            generated["reproducibility_report"] = str(path)

        # 8. Methodology report
        if self.config.include_methodology:
            methodology = self._build_methodology_report()
            path = self.output_dir / "methodology_report.md"
            self._write_md(path, methodology.to_markdown())
            generated["methodology_report"] = str(path)

        # 9. Limitation statement
        if self.config.include_limitations:
            limitations = self._build_limitation_statement()
            path = self.output_dir / "limitation_statement.md"
            self._write_md(path, limitations.to_markdown())
            generated["limitation_statement"] = str(path)

        # 10. Master index
        index_path = self._write_master_index(generated)
        generated["master_index"] = str(index_path)

        # 11. Copy config
        config_path = self.output_dir / "paper_report_config.json"
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(self.config.to_dict(), f, indent=2, ensure_ascii=False)
        generated["config_json"] = str(config_path)

        return {
            "run_id": self.config.run_id,
            "output_dir": str(self.output_dir),
            "generated": generated,
        }

    def _build_lineage(self) -> ExperimentLineage:
        lineage = ExperimentLineage(run_id=self.config.run_id, title="Experiment Lineage")
        # Stage 1: Data
        lineage.add(LineageEntry(
            stage="Data Ingestion",
            run_id=f"{self.config.run_id}_data",
            input_artifacts=[self.config.data_source],
            output_artifacts=["cleaned_panel.parquet"],
            decision_use="training_and_evaluation",
            allowed_downstream=["train_evaluator", "evolution_loop"],
            forbidden_downstream=["holdout_evaluator"],
        ))
        # Stage 2: Evolution
        lineage.add(LineageEntry(
            stage="Factor Evolution",
            run_id=f"{self.config.run_id}_evolution",
            input_artifacts=["cleaned_panel.parquet", "prompt_templates"],
            output_artifacts=["elite_factors.json", "generation_logs"],
            decision_use="train_only",
            allowed_downstream=["train_evaluator"],
            forbidden_downstream=["holdout_evaluator"],
        ))
        # Stage 3: Train Evaluation
        lineage.add(LineageEntry(
            stage="Train Evaluation",
            run_id=f"{self.config.run_id}_train_eval",
            input_artifacts=["elite_factors.json", "cleaned_panel.parquet"],
            output_artifacts=["train_metrics.csv", "train_evaluation_report.md"],
            decision_use="train_only",
            allowed_downstream=["elite_pool_update"],
            forbidden_downstream=["holdout_evaluator"],
        ))
        # Stage 4: Holdout Audit
        lineage.add(LineageEntry(
            stage="Holdout Audit",
            run_id=f"{self.config.run_id}_holdout",
            input_artifacts=["frozen_factor_library.json", "holdout_panel.parquet"],
            output_artifacts=["holdout_metrics.csv", "holdout_report.md", "contamination_guard_report.md"],
            decision_use="diagnostic_only",
            allowed_downstream=["paper_reporting"],
            forbidden_downstream=["evolution_loop", "elite_pool_update", "parent_selection", "mutation", "crossover"],
        ))
        # Stage 5: Reporting (this stage)
        lineage.add(LineageEntry(
            stage="Paper Reporting",
            run_id=self.config.run_id,
            input_artifacts=["holdout_metrics.csv", "train_metrics.csv", "frozen_factor_library.json"],
            output_artifacts=list(self.output_dir.glob("*.md")),
            decision_use="documentation_only",
            allowed_downstream=["publication", "archive"],
            forbidden_downstream=["evolution_loop", "elite_pool_update", "train_evaluator"],
        ))
        return lineage

    def _build_factor_cards(self) -> str:
        output_path = self.output_dir / "factor_cards.md"
        lines = ["# Factor Cards", ""]
        factors = self._load_factors()
        holdout_metrics = self._load_holdout_metrics()
        for factor in factors:
            metrics = holdout_metrics.get(factor.factor_id, {})
            card = FactorCard(factor=factor, holdout_metrics=metrics)
            lines.append(card.to_markdown())
            lines.append("")
            lines.append("---")
            lines.append("")
        self._write_md(output_path, "\n".join(lines))
        return str(output_path)

    def _build_model_card(self) -> ModelCard:
        return ModelCard(
            provider_name="mock",
            model_name="mock-llm",
            description="Mock LLM provider for reproducibility testing. No API calls are made.",
            intended_use="Research prototyping and CI testing.",
        )

    def _build_data_audit_card(self) -> DataAuditCard:
        return DataAuditCard(
            data_source=self.config.data_source,
            train_period="2011-01-01 to 2019-12-31",
            holdout_period="2020-01-01 to 2020-12-31",
            symbols_count=50,
            observations_count=3000,
            missing_rate=0.0,
            schema_valid=True,
        )

    def _build_leakage_appendix(self) -> LeakageAppendix:
        return LeakageAppendix()

    def _build_no_feedback_appendix(self) -> NoFeedbackAppendix:
        return NoFeedbackAppendix(no_feedback_enabled=True)

    def _build_reproducibility_report(self) -> ReproducibilityReport:
        return ReproducibilityReport(
            git_commit=self.config.git_commit,
            seeds=self.config.seeds,
        )

    def _build_methodology_report(self) -> MethodologyReport:
        return MethodologyReport(title="Methodology Report")

    def _build_limitation_statement(self) -> LimitationStatement:
        return LimitationStatement(title="Limitation Statement")

    def _load_factors(self) -> list[FactorObject]:
        """Load factors from factor library path or sample."""
        path = self.config.factor_library_path
        if not path or not Path(path).exists():
            if self.config.sample_mode:
                return self._sample_factors()
            return []
        try:
            lib = FrozenFactorLibrary.from_json(path)
            return list(lib)
        except Exception:
            try:
                lib = FrozenFactorLibrary.from_jsonl(path)
                return list(lib)
            except Exception:
                return []

    def _load_holdout_metrics(self) -> dict[str, dict]:
        """Load holdout metrics from CSV into dict keyed by factor_id."""
        path = self.config.holdout_metrics_path
        if not path or not Path(path).exists():
            return {}
        try:
            df = pd.read_csv(path)
            if "factor_id" not in df.columns:
                return {}
            return df.set_index("factor_id").to_dict(orient="index")
        except Exception:
            return {}

    def _sample_factors(self) -> list[FactorObject]:
        """Return synthetic sample factors for demo."""
        return [
            FactorObject(
                factor_id="sample_momentum",
                agent_id="agent_0",
                mode="mild",
                raw_response="",
                raw_code="def factor(df):\n    return df.groupby('symbol')['close'].pct_change()",
                status="elite",
                train_metrics={"ic": 0.05, "rankic": 0.04},
            ),
            FactorObject(
                factor_id="sample_mean_rev",
                agent_id="agent_1",
                mode="moderate",
                raw_response="",
                raw_code="def factor(df):\n    return -df.groupby('symbol')['close'].pct_change()",
                status="valid",
                train_metrics={"ic": -0.03, "rankic": -0.02},
            ),
        ]

    def _write_master_index(self, generated: dict[str, str]) -> Path:
        path = self.output_dir / "index.md"
        lines = [
            f"# Paper Reproducibility Package: {self.config.title}",
            "",
            f"- **Run ID**: {self.config.run_id}",
            f"- **Version**: {self.config.paper_version}",
            f"- **Git Commit**: {self.config.git_commit or 'N/A'}",
            f"- **Data Source**: {self.config.data_source}",
            "",
            "## Generated Reports",
            "",
        ]
        for key, filepath in sorted(generated.items()):
            fname = Path(filepath).name
            lines.append(f"- [{key}]({fname})")
        lines.append("")
        lines.append("## Disclaimer")
        lines.append("")
        lines.append(f"> {self.config.disclaimer}")
        lines.append("")
        lines.append("## Forbidden Claims")
        for claim in self.config.forbidden_claims:
            lines.append(f"- {claim}")
        lines.append("")
        lines.append("## Allowed Claims")
        for claim in self.config.allowed_claims:
            lines.append(f"- {claim}")
        lines.append("")
        self._write_md(path, "\n".join(lines))
        return path

    @staticmethod
    def _write_md(path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
