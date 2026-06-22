"""OffspringGenerator — orchestrates mutation, crossover, validation, and deduplication.

Never reads test_metrics.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Optional

from cogalpha.evolution.factor_genome import FactorGenome
from cogalpha.evolution.mutation_operator import MutationOperator, MutationConfig
from cogalpha.evolution.crossover_operator import CrossoverOperator, CrossoverConfig
from cogalpha.evolution.offspring_validation import OffspringValidator


@dataclass
class OffspringGenerationConfig:
    """Configuration for offspring generation."""

    mutation_rate: float = 0.7
    crossover_rate: float = 0.3
    max_offspring_per_parent: int = 3
    max_offspring_total: int = 20
    variable_pool: list[str] = None
    constant_pool: list[float] = None
    seed: Optional[int] = None
    max_expression_length: int = 2000

    def __post_init__(self):
        if self.variable_pool is None:
            self.variable_pool = ["size", "lev", "roa", "growth", "turnover", "bm", "tobin_q", "momentum", "volatility"]
        if self.constant_pool is None:
            self.constant_pool = [-2.0, -1.0, -0.5, 0.5, 1.0, 2.0]


@dataclass
class OffspringGenerationResult:
    """Result of offspring generation."""

    offspring: list[FactorGenome] = field(default_factory=list)
    rejected: list[dict[str, Any]] = field(default_factory=list)
    diagnostics: dict[str, Any] = field(default_factory=dict)


class OffspringGenerator:
    """Generate, validate, and deduplicate offspring from selected parents."""

    def __init__(self, config: Optional[OffspringGenerationConfig] = None):
        self.config = config or OffspringGenerationConfig()
        self._rng = random.Random(self.config.seed)
        self._validator = OffspringValidator(max_length=self.config.max_expression_length)

    def generate(
        self,
        parents: list[FactorGenome],
        generation_id: int = 0,
        existing_fingerprints: Optional[set[str]] = None,
    ) -> OffspringGenerationResult:
        """Generate offspring from parents.

        Args:
            parents: List of parent FactorGenome instances.
            generation_id: Generation ID for provenance.
            existing_fingerprints: Set of fingerprints to deduplicate against.

        Returns:
            OffspringGenerationResult with validated, deduplicated offspring.
        """
        if existing_fingerprints is None:
            existing_fingerprints = set()

        offspring_raw: list[FactorGenome] = []
        rejected: list[dict[str, Any]] = []
        operator_counts: dict[str, int] = {}

        # Strip test_metrics from any parent metadata
        parent_ids = [p.factor_id for p in parents]

        if not parents:
            return OffspringGenerationResult(
                offspring=[],
                rejected=[],
                diagnostics={
                    "generation_id": generation_id,
                    "parent_count": 0,
                    "mutation_count": 0,
                    "crossover_count": 0,
                    "valid_offspring_count": 0,
                    "rejected_count": 0,
                    "duplicate_count": 0,
                    "ignored_fields": ["test_metrics"],
                    "parent_ids": parent_ids,
                    "offspring_ids": [],
                    "operator_counts": {},
                    "seed": self.config.seed,
                },
            )

        # 1. Mutation
        mut_config = MutationConfig(
            mutation_rate=self.config.mutation_rate,
            max_offspring_per_parent=self.config.max_offspring_per_parent,
            variable_pool=self.config.variable_pool,
            constant_pool=self.config.constant_pool,
            seed=self._rng.randint(0, 2**31 - 1),
        )
        mutator = MutationOperator(mut_config)
        mutation_count = 0
        for parent in parents:
            children = mutator.mutate(parent)
            mutation_count += len(children)
            for child in children:
                op = child.metadata.get("operator", "unknown")
                operator_counts[op] = operator_counts.get(op, 0) + 1
            offspring_raw.extend(children)

        # 2. Crossover
        cross_config = CrossoverConfig(
            crossover_rate=self.config.crossover_rate,
            max_children=self.config.max_offspring_per_parent,
            seed=self._rng.randint(0, 2**31 - 1),
        )
        crosser = CrossoverOperator(cross_config)
        crossover_count = 0
        if len(parents) >= 2:
            for i in range(len(parents)):
                for j in range(i + 1, len(parents)):
                    children = crosser.crossover(parents[i], parents[j])
                    crossover_count += len(children)
                    for child in children:
                        op = child.metadata.get("operator", "unknown")
                        operator_counts[op] = operator_counts.get(op, 0) + 1
                    offspring_raw.extend(children)

        # 3. Validation + deduplication
        valid_offspring: list[FactorGenome] = []
        seen_fps = set(existing_fingerprints)
        duplicate_count = 0

        for child in offspring_raw:
            # Validation
            val_result = self._validator.validate(child)
            if not val_result.is_valid:
                rejected.append({
                    "factor_id": child.factor_id,
                    "reason": val_result.reason,
                    "expression": child.expression,
                    "warnings": val_result.warnings,
                })
                continue

            # Deduplication
            fp = child.fingerprint()
            if fp in seen_fps:
                duplicate_count += 1
                rejected.append({
                    "factor_id": child.factor_id,
                    "reason": "duplicate_fingerprint",
                    "expression": child.expression,
                })
                continue

            seen_fps.add(fp)
            valid_offspring.append(child)

        # 4. Cap total offspring
        if len(valid_offspring) > self.config.max_offspring_total:
            valid_offspring = valid_offspring[:self.config.max_offspring_total]

        # 5. Build diagnostics
        diagnostics = {
            "generation_id": generation_id,
            "parent_count": len(parents),
            "mutation_count": mutation_count,
            "crossover_count": crossover_count,
            "valid_offspring_count": len(valid_offspring),
            "rejected_count": len(rejected),
            "duplicate_count": duplicate_count,
            "ignored_fields": ["test_metrics"],
            "parent_ids": parent_ids,
            "offspring_ids": [c.factor_id for c in valid_offspring],
            "operator_counts": operator_counts,
            "seed": self.config.seed,
        }

        return OffspringGenerationResult(
            offspring=valid_offspring,
            rejected=rejected,
            diagnostics=diagnostics,
        )
