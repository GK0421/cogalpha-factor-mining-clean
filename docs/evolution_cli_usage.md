# Evolution CLI Usage

## Programmatic API

```python
from cogalpha.cli.evolve import run_train_only_evolution
from cogalpha.factors.object import FactorObject
from cogalpha.evolution.generation_config import GenerationConfig

# Load candidates
candidates = [
    FactorObject(factor_id="f1", agent_id="a", mode="test", raw_response="r", raw_code="rank(roa)"),
    FactorObject(factor_id="f2", agent_id="a", mode="test", raw_response="r", raw_code="zscore(size)"),
]

# Run evolution
config = GenerationConfig(max_generations=3, seed=42)
result = run_train_only_evolution(candidates, config=config)

print(result.summary())
```

## CLI (Python module)

```bash
python -m cogalpha.cli.evolve --help
```

## Configuration

Key `GenerationConfig` fields:

| Field | Default | Description |
|-------|---------|-------------|
| `max_generations` | 3 | Number of generations |
| `elite_size` | 5 | Top factors to keep per generation |
| `parent_count` | 4 | Number of parents for offspring |
| `ranking_metric` | `"train_ic"` | Primary metric for ranking |
| `maximize` | True | Whether higher is better |
| `mutation_rate` | 0.7 | Probability of mutation |
| `crossover_rate` | 0.3 | Probability of crossover |
| `seed` | 42 | Random seed |
| `evaluation_seed` | 42 | Evaluator seed |

## Outputs

When `output_dir` is specified:
- `run_summary.json`: overall run summary
- `audit_trail.jsonl`: per-generation audit
- `generation_summary.csv`: generation stats
- `best_factors.csv`: final elite factors
