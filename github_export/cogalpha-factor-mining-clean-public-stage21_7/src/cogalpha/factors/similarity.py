"""Factor similarity computation and deduplication.

All similarity checks use train-period data only.
Test-period data is never used for deduplication.
"""

from __future__ import annotations

import hashlib
import re
from typing import Optional

import numpy as np
import pandas as pd

from cogalpha.factors.object import FactorObject


class FactorSimilarityChecker:
    """Check similarity between factors and prune duplicates."""

    def __init__(
        self,
        code_hash_threshold: float = 1.0,  # exact match
        func_name_threshold: float = 1.0,  # exact match
        correlation_threshold: float = 0.90,
        metric_profile_threshold: float = 0.95,
    ):
        self.code_hash_threshold = code_hash_threshold
        self.func_name_threshold = func_name_threshold
        self.correlation_threshold = correlation_threshold
        self.metric_profile_threshold = metric_profile_threshold

    @staticmethod
    def extract_func_name(code: str) -> str:
        """Extract the first function name from Python code."""
        match = re.search(r"def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", code)
        return match.group(1) if match else ""

    @staticmethod
    def compute_code_hash(code: str) -> str:
        """Compute normalized code hash (stripping whitespace/comments)."""
        # Remove comments and extra whitespace for canonical hash
        lines = code.splitlines()
        cleaned = []
        for line in lines:
            line = line.split("#")[0].strip()
            if line:
                cleaned.append(line)
        canonical = "\n".join(cleaned)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]

    def _metric_profile(self, factor: FactorObject) -> np.ndarray:
        """Build a metric profile vector from train metrics."""
        keys = ["ic", "rankic", "icir", "rankicir", "long_short_return"]
        return np.array([factor.train_metrics.get(k, 0.0) for k in keys], dtype=float)

    def metric_similarity(self, a: FactorObject, b: FactorObject) -> float:
        """Cosine similarity of metric profiles."""
        va = self._metric_profile(a)
        vb = self._metric_profile(b)
        norm_a = np.linalg.norm(va)
        norm_b = np.linalg.norm(vb)
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return float(np.dot(va, vb) / (norm_a * norm_b))

    def correlation_similarity(
        self,
        a: FactorObject,
        b: FactorObject,
        factor_values: Optional[dict[str, pd.Series]] = None,
    ) -> float:
        """Pearson correlation of factor values (if provided)."""
        if factor_values is None:
            return 0.0
        va = factor_values.get(a.factor_id)
        vb = factor_values.get(b.factor_id)
        if va is None or vb is None:
            return 0.0
        # Align and compute correlation
        aligned = pd.concat([va, vb], axis=1).dropna()
        if len(aligned) < 2:
            return 0.0
        corr = aligned.corr().iloc[0, 1]
        return 0.0 if np.isnan(corr) else abs(float(corr))

    def are_similar(
        self,
        a: FactorObject,
        b: FactorObject,
        factor_values: Optional[dict[str, pd.Series]] = None,
    ) -> bool:
        """Return True if two factors are considered similar/duplicate."""
        # 1. Code hash exact match
        if a.code_hash and b.code_hash and a.code_hash == b.code_hash:
            return True

        # 2. Function name exact match
        name_a = self.extract_func_name(a.raw_code)
        name_b = self.extract_func_name(b.raw_code)
        if name_a and name_b and name_a == name_b:
            return True

        # 3. Factor value correlation
        corr = self.correlation_similarity(a, b, factor_values)
        if corr >= self.correlation_threshold:
            return True

        # 4. Metric profile similarity
        metric_sim = self.metric_similarity(a, b)
        if metric_sim >= self.metric_profile_threshold:
            return True

        return False

    def prune(
        self,
        factors: list[FactorObject],
        factor_values: Optional[dict[str, pd.Series]] = None,
    ) -> tuple[list[FactorObject], list[tuple[str, str, str]]]:
        """Prune duplicates, keeping the highest train_score in each cluster.

        Returns:
            (kept_factors, pruned_list) where pruned_list is
            (kept_id, removed_id, reason) tuples.
        """
        if not factors:
            return [], []

        # Sort by rank_score descending (train score only)
        sorted_factors = sorted(factors, key=lambda x: x.rank_score, reverse=True)

        kept: list[FactorObject] = []
        pruned: list[tuple[str, str, str]] = []
        group_id = 0

        for f in sorted_factors:
            assigned = False
            for k in kept:
                if self.are_similar(f, k, factor_values):
                    reason = f"similar to {k.factor_id}"
                    if f.code_hash == k.code_hash:
                        reason = "code_hash_match"
                    elif self.extract_func_name(f.raw_code) == self.extract_func_name(k.raw_code):
                        reason = "func_name_match"
                    pruned.append((k.factor_id, f.factor_id, reason))
                    f.similarity_group = k.similarity_group
                    assigned = True
                    break
            if not assigned:
                f.similarity_group = group_id
                group_id += 1
                kept.append(f)

        return kept, pruned

    def similarity_report(
        self,
        pruned: list[tuple[str, str, str]],
        output_path: Optional[str] = None,
    ) -> str:
        """Generate a markdown similarity report."""
        lines = ["# Similarity Pruning Report", "", f"Total pruned: {len(pruned)}", ""]
        if pruned:
            lines.append("| Kept Factor | Removed Factor | Reason |")
            lines.append("|-------------|----------------|--------|")
            for kept_id, removed_id, reason in pruned:
                lines.append(f"| {kept_id} | {removed_id} | {reason} |")
        else:
            lines.append("No duplicates found.")
        lines.append("")
        lines.append("> Note: Similarity checks use train-period metrics only. "
                     "Test-period data is not used for deduplication.")
        md = "\n".join(lines)
        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(md)
        return md
