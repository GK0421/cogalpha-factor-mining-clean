"""Generation runner for iterative N-generation evolution.

Orchestrates: evaluate → rank → elite → select → generate offspring → repeat.
Never uses test metrics.
"""

from __future__ import annotations

from typing import Any

from cogalpha.evaluation.evaluation_audit import EvaluationAudit
from cogalpha.evaluation.evaluation_result import EvaluationResult
from cogalpha.evaluation.train_evaluator import MockTrainEvaluator
from cogalpha.evaluation.candidate_update import apply_evaluation_results
from cogalpha.evolution.checkpoint import CheckpointManager, ResumeState
from cogalpha.evolution.elite_pool import ElitePool
from cogalpha.evolution.evolution_loop import EvolutionLoop, EvolutionLoopConfig
from cogalpha.evolution.evolution_result import EvolutionResult
from cogalpha.evolution.generation_config import GenerationConfig
from cogalpha.evolution.generation_report import GenerationRunResult
from cogalpha.evolution.parent_selector import ParentSelector, ParentSelectorConfig
from cogalpha.evolution.termination import (
    CompositeTerminator,
    MaxGenerationTerminator,
    NoImprovementTerminator,
)


class GenerationRunner:
    """Run N generations of train-only factor evolution."""

    def __init__(
        self,
        config: GenerationConfig | None = None,
        evaluator: Any | None = None,
        checkpoint_manager: CheckpointManager | None = None,
    ):
        self.config = config or GenerationConfig()
        self.config.validate()
        self.evaluator = evaluator or MockTrainEvaluator(seed=self.config.evaluation_seed or 42)
        self.checkpoint_manager = checkpoint_manager or CheckpointManager()

        # Build terminators
        terminators = [MaxGenerationTerminator(self.config.max_generations)]
        if self.config.stop_if_no_improvement_rounds is not None:
            terminators.append(
                NoImprovementTerminator(
                    self.config.stop_if_no_improvement_rounds,
                    self.config.min_improvement,
                )
            )
        self.terminator = CompositeTerminator(terminators)

    def run(
        self,
        initial_candidates: list[Any],
        train_data: Any = None,
    ) -> GenerationRunResult:
        """Run the full evolution."""
        # Build evolution loop config
        loop_config = EvolutionLoopConfig(
            elite_size=self.config.elite_size,
            parent_count=self.config.parent_count,
            parent_selection_strategy=self.config.parent_selection_strategy,
            seed=self.config.seed or 42,
            maximize=self.config.maximize,
            enable_offspring_generation=self.config.enable_offspring_generation,
            mutation_rate=self.config.mutation_rate,
            crossover_rate=self.config.crossover_rate,
            max_offspring_per_parent=self.config.max_offspring_per_parent,
            max_offspring_total=self.config.max_offspring_total,
            variable_pool=self.config.variable_pool,
            constant_pool=self.config.constant_pool,
        )

        loop = EvolutionLoop(loop_config)
        generations: list[EvolutionResult] = []
        audit_trail: list[dict] = []
        best_factor = None
        best_score = None

        current_candidates = list(initial_candidates)

        for generation_id in range(self.config.max_generations):
            # 1. Evaluate (if enabled)
            if self.config.enable_train_evaluation:
                eval_results = self.evaluator.evaluate_batch(current_candidates, train_data)
                current_candidates = apply_evaluation_results(current_candidates, eval_results)

                # Build evaluation audit
                valid_count = sum(1 for r in eval_results if r.is_valid())
                audit = EvaluationAudit(
                    generation_id=generation_id,
                    evaluator_name=getattr(self.evaluator, "__class__", type(self.evaluator)).__name__,
                    candidate_count=len(current_candidates),
                    evaluated_count=len(eval_results),
                    valid_count=valid_count,
                    invalid_count=len(eval_results) - valid_count,
                    metric_names=list(eval_results[0].train_metrics.keys()) if eval_results else [],
                    ignored_fields=["test_metrics"],
                    seed=self.config.evaluation_seed,
                )
                audit_trail.append(audit.to_dict())

            # 2. Run evolution loop for this generation
            result = loop.run_single_generation(current_candidates, generation_id=generation_id)
            generations.append(result)

            # 3. Track best factor
            if result.ranked_candidates:
                top = result.ranked_candidates[0]
                score = top.rank_score
                if best_score is None or (self.config.maximize and score > best_score) or (not self.config.maximize and score < best_score):
                    best_score = score
                    best_factor = top

            # 4. Checkpoint
            run_id = f"run_{self.config.seed or 0}"
            self.checkpoint_manager.save_generation(run_id, generation_id, result)
            self.checkpoint_manager.save_resume_state(
                ResumeState(
                    last_generation_id=generation_id,
                    candidates_for_next_generation=result.ranked_candidates,
                    elite_pool_snapshot=result.elite_factors,
                    config_snapshot=self.config.to_dict(),
                    seed=self.config.seed,
                    audit_summary={"entries": len(audit_trail)},
                ),
                run_id,
            )

            # 5. Check termination
            term_result = self.terminator.check(generation_id + 1, best_score)
            if term_result.should_stop:
                break

            # 6. Next generation candidates = current ranked + offspring
            next_candidates = list(result.ranked_candidates)
            if self.config.enable_offspring_generation and result.offspring_candidates:
                # Convert offspring genomes to FactorObject-like candidates for next generation
                for off in result.offspring_candidates:
                    # Simple conversion: create a minimal FactorObject-like object
                    from cogalpha.factors.object import FactorObject
                    cand = FactorObject(
                        factor_id=off.factor_id,
                        agent_id="offspring",
                        mode="evolution",
                        raw_response=off.expression,
                        raw_code=off.expression,
                        generation=generation_id + 1,
                        parent_ids=off.metadata.get("parent_ids", []),
                        operation_type=off.metadata.get("operator", "offspring").split(":")[0] if ":" in off.metadata.get("operator", "") else "offspring",
                    )
                    next_candidates.append(cand)
            current_candidates = next_candidates

        # Build final result
        final_elite = generations[-1].elite_factors if generations else []
        best_train_metrics = getattr(best_factor, "train_metrics", {}) if best_factor else {}

        return GenerationRunResult(
            generations=generations,
            final_elite=final_elite,
            best_factor=best_factor,
            best_train_metrics=best_train_metrics,
            run_diagnostics={
                "total_generations": len(generations),
                "best_score": best_score,
                "termination_reason": term_result.reason if generations else "none",
                "ignored_fields": ["test_metrics"],
            },
            audit_trail=audit_trail,
            config_snapshot=self.config.to_dict(),
        )
