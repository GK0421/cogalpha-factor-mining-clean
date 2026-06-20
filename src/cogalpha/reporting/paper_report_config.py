"""Configuration dataclass for paper-grade reporting."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class PaperReportConfig:
    """Configuration for generating a paper-grade reproducibility report.

    Attributes:
        run_id: Unique identifier for this report run.
        output_root: Directory where reports are written.
        title: Paper/report title.
        authors: List of authors.
        institution: Author institution.
        paper_version: Version string for this report.
        sample_mode: If True, use synthetic data and sample factor library.
        include_lineage: Include experiment lineage table.
        include_factor_cards: Include per-factor documentation cards.
        include_model_card: Include LLM abstraction model card.
        include_data_audit: Include data quality audit card.
        include_leakage_appendix: Include leakage control appendix.
        include_no_feedback_appendix: Include no-feedback rule appendix.
        include_reproducibility: Include reproducibility report.
        include_methodology: Include methodology report.
        include_limitations: Include limitation statement.
        git_commit: Optional git commit hash.
        data_source: Description of data source (e.g., 'synthetic', 'akshare').
        factor_library_path: Path to frozen factor library JSON/JSONL.
        holdout_contract_path: Path to holdout contract JSON.
        holdout_metrics_path: Path to holdout metrics CSV.
        train_evaluation_path: Path to train evaluation results.
        experiment_manifest_path: Path to experiment manifest JSON.
        seeds: Dict of seeds used (e.g., {"numpy": 42, "random": 42}).
        disclaimer: Mandatory disclaimer text.
        allowed_claims: List of claims this report is allowed to make.
        forbidden_claims: List of claims this report must NOT make.
    """

    run_id: str = "paper_report_default"
    output_root: str = "outputs/paper_reporting"
    title: str = "CogAlpha Factor Mining: Reproducibility Report"
    authors: list[str] = field(default_factory=list)
    institution: str = ""
    paper_version: str = "1.0.0"
    sample_mode: bool = False
    include_lineage: bool = True
    include_factor_cards: bool = True
    include_model_card: bool = True
    include_data_audit: bool = True
    include_leakage_appendix: bool = True
    include_no_feedback_appendix: bool = True
    include_reproducibility: bool = True
    include_methodology: bool = True
    include_limitations: bool = True
    git_commit: str = ""
    data_source: str = "synthetic"
    factor_library_path: str = ""
    holdout_contract_path: str = ""
    holdout_metrics_path: str = ""
    train_evaluation_path: str = ""
    experiment_manifest_path: str = ""
    seeds: dict = field(default_factory=dict)
    disclaimer: str = (
        "This report is for research reproducibility and documentation only. "
        "It is not investment advice. No buy or sell recommendations are made. "
        "Past performance does not guarantee future results."
    )
    allowed_claims: list[str] = field(default_factory=lambda: [
        "We document the methodology used to generate factors.",
        "We report in-sample and out-of-sample metrics as diagnostic statistics.",
        "We disclose data sources, preprocessing steps, and limitations.",
    ])
    forbidden_claims: list[str] = field(default_factory=lambda: [
        "stable alpha",
        "buy recommendation",
        "sell recommendation",
        "investment advice",
        "guaranteed return",
        "risk-free",
        "outperformance guarantee",
    ])

    def to_dict(self) -> dict:
        """Return serializable dictionary."""
        return {
            "run_id": self.run_id,
            "output_root": self.output_root,
            "title": self.title,
            "authors": self.authors,
            "institution": self.institution,
            "paper_version": self.paper_version,
            "sample_mode": self.sample_mode,
            "include_lineage": self.include_lineage,
            "include_factor_cards": self.include_factor_cards,
            "include_model_card": self.include_model_card,
            "include_data_audit": self.include_data_audit,
            "include_leakage_appendix": self.include_leakage_appendix,
            "include_no_feedback_appendix": self.include_no_feedback_appendix,
            "include_reproducibility": self.include_reproducibility,
            "include_methodology": self.include_methodology,
            "include_limitations": self.include_limitations,
            "git_commit": self.git_commit,
            "data_source": self.data_source,
            "factor_library_path": self.factor_library_path,
            "holdout_contract_path": self.holdout_contract_path,
            "holdout_metrics_path": self.holdout_metrics_path,
            "train_evaluation_path": self.train_evaluation_path,
            "experiment_manifest_path": self.experiment_manifest_path,
            "seeds": self.seeds,
            "disclaimer": self.disclaimer,
            "allowed_claims": self.allowed_claims,
            "forbidden_claims": self.forbidden_claims,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PaperReportConfig":
        """Restore from dictionary."""
        # Only use known fields
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(**known)
