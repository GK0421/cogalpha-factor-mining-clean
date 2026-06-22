"""CrossoverOperator — combines two parent genomes into offspring.

Never reads test_metrics.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Optional

from cogalpha.evolution.factor_genome import FactorGenome


@dataclass
class CrossoverConfig:
    """Configuration for crossover operations."""

    crossover_rate: float = 1.0
    max_children: int = 2
    weight_pool: list[float] = None
    seed: Optional[int] = None

    def __post_init__(self):
        if self.weight_pool is None:
            self.weight_pool = [0.3, 0.5, 0.7]


class CrossoverOperator:
    """Generate child genomes from two parent genomes."""

    def __init__(self, config: Optional[CrossoverConfig] = None):
        self.config = config or CrossoverConfig()
        self._rng = random.Random(self.config.seed)
        self._crossover_registry = {
            "expression_mix": self._crossover_expression_mix,
            "weighted_combine": self._crossover_weighted_combine,
        }

    def crossover(self, parent1: FactorGenome, parent2: FactorGenome) -> list[FactorGenome]:
        """Generate child genomes from two parents.

        Returns a list of FactorGenome instances.
        """
        if self.config.crossover_rate <= 0 or self.config.max_children <= 0:
            return []

        if not parent1.expression or not parent2.expression:
            return []

        # Canonicalize: order parents by factor_id to ensure order-independent
        # fingerprinting for reproducibility
        p1, p2 = (parent1, parent2) if parent1.factor_id <= parent2.factor_id else (parent2, parent1)

        children = []
        strategies = list(self._crossover_registry.keys())
        for _ in range(self.config.max_children):
            if self._rng.random() > self.config.crossover_rate:
                continue
            strategy = self._rng.choice(strategies)
            cross_fn = self._crossover_registry[strategy]
            new_expr = cross_fn(p1.expression, p2.expression)
            if new_expr and new_expr not in (p1.expression, p2.expression):
                child = FactorGenome(
                    factor_id=self._new_id(),
                    expression=new_expr,
                    metadata={
                        "parent_ids": [p1.factor_id, p2.factor_id],
                        "operator": f"crossover:{strategy}",
                        "source_expressions": [p1.expression, p2.expression],
                        "seed": self.config.seed,
                    },
                )
                children.append(child)

        return children

    def crossover_by_type(self, parent1: FactorGenome, parent2: FactorGenome, cross_type: str) -> FactorGenome | None:
        """Apply a specific crossover type to two parents.

        Returns a single FactorGenome or None.
        """
        if not parent1.expression or not parent2.expression:
            return None
        cross_fn = self._crossover_registry.get(cross_type)
        if cross_fn is None:
            return None
        # Canonicalize order
        p1, p2 = (parent1, parent2) if parent1.factor_id <= parent2.factor_id else (parent2, parent1)
        new_expr = cross_fn(p1.expression, p2.expression)
        if new_expr and new_expr not in (p1.expression, p2.expression):
            return FactorGenome(
                factor_id=self._new_id(),
                expression=new_expr,
                metadata={
                    "parent_ids": [p1.factor_id, p2.factor_id],
                    "operator": f"crossover:{cross_type}",
                    "source_expressions": [p1.expression, p2.expression],
                    "seed": self.config.seed,
                },
            )
        return None

    def _crossover_expression_mix(self, expr1: str, expr2: str) -> str:
        """Combine two expressions with a random operator."""
        ops = ["+", "-"]
        op = self._rng.choice(ops)
        return f"({expr1}) {op} ({expr2})"

    def _crossover_weighted_combine(self, expr1: str, expr2: str) -> str:
        """Weighted linear combination."""
        w = self._rng.choice(self.config.weight_pool)
        w2 = round(1.0 - w, 2)
        return f"{w} * ({expr1}) + {w2} * ({expr2})"

    def _new_id(self) -> str:
        return f"cross_{self._rng.randint(100000, 999999)}"

    def supported_types(self) -> list[str]:
        """Return list of supported crossover types."""
        return list(self._crossover_registry.keys())
