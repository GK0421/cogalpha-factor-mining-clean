# Train-Only Evaluation Contract

## Why Train-Only?

Using test metrics during evolution causes **data leakage** and overfitting. The evolution engine must make all decisions (ranking, elite selection, parent selection) based solely on train-period performance.

## Contract Rules

1. **Input sanitization**: Any `test_metrics` on candidates are stripped before evaluation.
2. **Output validation**: Evaluators must only return metrics prefixed with `train_`.
3. **Forbidden keys**: `test_metrics`, `test_score`, `holdout_metrics`, `holdout_score` are rejected.
4. **No network**: Evaluators must not access external APIs or databases.
5. **Deterministic**: Same candidate + same seed → same result.

## MockTrainEvaluator

The default evaluator for testing/demo uses `sha256(expression + seed)` to generate stable pseudo-random train metrics. It does not use Python's built-in `hash()`.

## Extending with Real Evaluators

To use a real evaluator:

```python
from cogalpha.evaluation import TrainEvaluator, EvaluationResult

class MyEvaluator:
    def evaluate_batch(self, candidates, train_data=None, config=None):
        results = []
        for c in candidates:
            # Compute train metrics on train_data only
            metrics = {"train_ic": compute_ic(c, train_data), ...}
            results.append(EvaluationResult(factor_id=c.factor_id, train_metrics=metrics))
        return results
```

Ensure your evaluator follows the `TrainEvaluator` protocol and never accesses test data.
