"""Reporting package for CogAlpha paper-grade reproducibility."""
from __future__ import annotations

from cogalpha.reporting.paper_report_config import PaperReportConfig
from cogalpha.reporting.experiment_lineage import ExperimentLineage
from cogalpha.reporting.factor_card import FactorCard
from cogalpha.reporting.model_card import ModelCard
from cogalpha.reporting.data_audit_card import DataAuditCard
from cogalpha.reporting.leakage_appendix import LeakageAppendix
from cogalpha.reporting.no_feedback_appendix import NoFeedbackAppendix
from cogalpha.reporting.reproducibility_report import ReproducibilityReport
from cogalpha.reporting.methodology_report import MethodologyReport
from cogalpha.reporting.limitation_statement import LimitationStatement
from cogalpha.reporting.paper_report_builder import PaperReportBuilder

__all__ = [
    "PaperReportConfig",
    "ExperimentLineage",
    "FactorCard",
    "ModelCard",
    "DataAuditCard",
    "LeakageAppendix",
    "NoFeedbackAppendix",
    "ReproducibilityReport",
    "MethodologyReport",
    "LimitationStatement",
    "PaperReportBuilder",
]
