"""MutationOperator — applies structural mutations to FactorGenome.

Never reads test_metrics.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass
from typing import Optional

from cogalpha.evolution.factor_genome import FactorGenome


DEFAULT_VARIABLE_POOL = ["size", "lev", "roa", "growth", "turnover", "bm", "tobin_q", "momentum", "volatility"]
DEFAULT_CONSTANT_POOL = [-2.0, -1.0, -0.5, 0.5, 1.0, 2.0]
DEFAULT_ALLOWED_OPERATORS = ["+", "-", "*", "/"]


@dataclass
class MutationConfig:
    """Configuration for mutation operations."""

    mutation_rate: float = 1.0
    max_offspring_per_parent: int = 3
    allowed_operators: list[str] = None
    variable_pool: list[str] = None
    constant_pool: list[float] = None
    seed: Optional[int] = None

    def __post_init__(self):
        if self.allowed_operators is None:
            self.allowed_operators = list(DEFAULT_ALLOWED_OPERATORS)
        if self.variable_pool is None:
            self.variable_pool = list(DEFAULT_VARIABLE_POOL)
        if self.constant_pool is None:
            self.constant_pool = list(DEFAULT_CONSTANT_POOL)


class MutationOperator:
    """Generate mutated offspring from a single parent genome."""

    def __init__(self, config: Optional[MutationConfig] = None):
        self.config = config or MutationConfig()
        self._rng = random.Random(self.config.seed)
        self._mutation_registry = {
            "add_constant_shift": self._mutate_add_constant_shift,
            "multiply_by_constant": self._mutate_multiply_by_constant,
            "replace_operator": self._mutate_replace_operator,
            "wrap_with_rank": self._mutate_wrap_with_rank,
            "wrap_with_zscore": self._mutate_wrap_with_zscore,
            "swap_variable": self._mutate_swap_variable,
        }

    def mutate(self, parent: FactorGenome) -> list[FactorGenome]:
        """Generate mutated offspring from a parent genome.

        Returns a list of FactorGenome instances.
        """
        if self.config.mutation_rate <= 0 or self.config.max_offspring_per_parent <= 0:
            return []

        if not parent.expression or not parent.expression.strip():
            return []

        offspring = []
        available_types = list(self._mutation_registry.keys())
        for _ in range(self.config.max_offspring_per_parent):
            if self._rng.random() > self.config.mutation_rate:
                continue
            mut_type = self._rng.choice(available_types)
            mutator = self._mutation_registry[mut_type]
            new_expr = mutator(parent.expression)
            if new_expr and new_expr != parent.expression:
                child = FactorGenome(
                    factor_id=self._new_id(),
                    expression=new_expr,
                    metadata={
                        "parent_ids": [parent.factor_id],
                        "operator": f"mutation:{mut_type}",
                        "source_expression": parent.expression,
                        "seed": self.config.seed,
                    },
                )
                offspring.append(child)

        return offspring

    def mutate_by_type(self, parent: FactorGenome, mut_type: str) -> FactorGenome | None:
        """Apply a specific mutation type to a parent.

        Returns a single FactorGenome or None if the mutation could not be applied.
        """
        if not parent.expression or not parent.expression.strip():
            return None
        mutator = self._mutation_registry.get(mut_type)
        if mutator is None:
            return None
        new_expr = mutator(parent.expression)
        if new_expr and new_expr != parent.expression:
            return FactorGenome(
                factor_id=self._new_id(),
                expression=new_expr,
                metadata={
                    "parent_ids": [parent.factor_id],
                    "operator": f"mutation:{mut_type}",
                    "source_expression": parent.expression,
                    "seed": self.config.seed,
                },
            )
        return None

    # ------------------------------------------------------------------
    # Individual mutation implementations
    # ------------------------------------------------------------------

    def _mutate_add_constant_shift(self, expr: str) -> str:
        """x -> x + c or x - c."""
        if not self.config.constant_pool:
            return expr
        c = self._rng.choice(self.config.constant_pool)
        op = "+" if c >= 0 else "-"
        abs_c = abs(c)
        return f"({expr}) {op} {abs_c}"

    def _mutate_multiply_by_constant(self, expr: str) -> str:
        """x -> x * c."""
        if not self.config.constant_pool:
            return expr
        c = self._rng.choice(self.config.constant_pool)
        # Avoid zero
        if c == 0:
            c = 1.0
        return f"({expr}) * {c}"

    def _mutate_replace_operator(self, expr: str) -> str:
        """Replace one operator with another."""
        ops = self.config.allowed_operators
        if len(ops) < 2:
            return expr
        # Find first operator in expression
        for op in ops:
            if op in expr:
                new_op = self._rng.choice([o for o in ops if o != op])
                return expr.replace(op, new_op, 1)
        return expr

    def _mutate_wrap_with_rank(self, expr: str) -> str:
        """x -> rank(x)."""
        return f"rank({expr})"

    def _mutate_wrap_with_zscore(self, expr: str) -> str:
        """x -> zscore(x)."""
        return f"zscore({expr})"

    def _mutate_swap_variable(self, expr: str) -> str:
        """Swap one variable name with another from the pool."""
        pool = self.config.variable_pool
        if not pool:
            return expr
        # Find a variable in the expression
        words = re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", expr)
        candidates = [w for w in words if w in pool]
        if not candidates:
            # Try swapping any word
            candidates = words
        if not candidates:
            return expr
        old_var = self._rng.choice(candidates)
        new_var = self._rng.choice([v for v in pool if v != old_var])
        if not new_var:
            return expr
        return re.sub(rf"\b{re.escape(old_var)}\b", new_var, expr, count=1)

    def _new_id(self) -> str:
        """Generate a new factor id."""
        return f"mut_{self._rng.randint(100000, 999999)}"

    def supported_types(self) -> list[str]:
        """Return list of supported mutation types."""
        return list(self._mutation_registry.keys())
