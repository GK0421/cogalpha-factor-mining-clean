# Appendix C: Factor Cards and Lineage Tracking

## 1. Factor Card Format Definition

Each discovered factor is documented by a **Factor Card**—a structured metadata record that captures the full provenance and diagnostic profile of the factor. The Factor Card is the atomic unit of the audit trail.

### Required Fields

| Field | Type | Description |
|-------|------|-------------|
| `factor_id` | `str` | Unique identifier (e.g., `F_20250901_001`). |
| `agent_id` | `str` | Identifier of the LLM agent or generation pipeline that produced the factor. |
| `mode` | `str` | Generation mode: `initial`, `mutation`, `crossover`, or `refinement`. |
| `generation` | `int` | Evolutionary generation number (0 for initial, 1+ for derived). |
| `parent_ids` | `List[str]` | IDs of parent factors if derived from mutation/crossover; empty for `initial`. |
| `code_hash` | `str` | SHA-256 hash of the cleaned, executable factor source code. |
| `prompt_hash` | `str` | SHA-256 hash of the prompt that generated this factor (see Appendix A). |
| `response_hash` | `str` | SHA-256 hash of the raw LLM response (see Appendix A). |
| `train_metrics` | `Dict` | In-sample performance metrics (IC, IR, Sharpe, turnover, etc.). |
| `test_metrics` | `Dict` | Same metrics computed on the test set (not used for selection). |
| `rank_score` | `float` | Composite score used to rank factors during the train-phase evolution. |
| `leakage_status` | `str` | One of: `PASS`, `FAIL`, `PENDING`. Result from Appendix B checks. |
| `quality_status` | `str` | One of: `ACCEPTED`, `REJECTED`, `PENDING`. Final disposition after all guards. |

### Optional Fields

| Field | Type | Description |
|-------|------|-------------|
| `creation_timestamp` | `str` | ISO 8601 timestamp of generation. |
| `llm_model` | `str` | Model name (e.g., `deepseek-chat`). |
| `llm_temperature` | `float` | Sampling temperature used. |
| `error_log` | `str` | Any traceback or compilation error encountered. |
| `notes` | `str` | Human or automated annotations. |

## 2. Example Factor Cards

### Example 1: `sample_momentum`

```yaml
factor_id: F_MOM_001
agent_id: agent_001
mode: initial
generation: 0
parent_ids: []
code_hash: a1b2c3d4e5f6... (SHA-256)
prompt_hash: 7a8b9c0d1e2f... (SHA-256)
response_hash: 3f4e5d6c7b8a... (SHA-256)
train_metrics:
  ic: 0.042
  ir: 0.38
  sharpe: 1.10
  turnover: 0.65
test_metrics:
  ic: 0.018
  ir: 0.22
  sharpe: 0.85
rank_score: 0.31
leakage_status: PASS
quality_status: ACCEPTED
```

**Note**: `test_metrics` are recorded for diagnostic purposes only. They are **not** used to select or rank factors during the evolutionary process. The `rank_score` is computed solely from `train_metrics` and structural properties.

### Example 2: `sample_mean_rev`

```yaml
factor_id: F_MR_001
agent_id: agent_002
mode: initial
generation: 0
parent_ids: []
code_hash: b2c3d4e5f6a7... (SHA-256)
prompt_hash: 8b9c0d1e2f3a... (SHA-256)
response_hash: 4e5d6c7b8a9b... (SHA-256)
train_metrics:
  ic: 0.035
  ir: 0.41
  sharpe: 1.05
  turnover: 0.72
test_metrics:
  ic: 0.012
  ir: 0.15
  sharpe: 0.62
rank_score: 0.28
leakage_status: PASS
quality_status: ACCEPTED
```

## 3. Factor Card ↔ Lineage Table Relationship

The **Lineage Table** is the global registry of all Factor Cards across all generations. It serves as the database of record for the evolutionary history.

- **One-to-One**: Each factor has exactly one Factor Card.
- **Many-to-One**: A Factor Card may reference multiple `parent_ids` (in the case of crossover) or none (initial generation).
- **Tree Traversal**: The Lineage Table allows forward and backward traversal—from any factor, one can trace its ancestry to the root generation or follow its descendants through subsequent mutations.
- **Immutability**: Once a Factor Card is committed to the Lineage Table, it is never modified. Any update (e.g., new metrics) creates a new Factor Card with a new `factor_id`. This append-only design ensures a complete, tamper-evident audit trail.
- **Holdout Snapshot**: At the end of the training phase, the Lineage Table is frozen. The `HoldoutEvaluator` receives a deep copy of the accepted factor subset, guaranteeing no post-holdout mutations can occur.

## 4. Current Status

| Item | Status | Note |
|------|--------|------|
| Factor Card schema | ✅ Implemented | YAML/JSON compatible. |
| Factor Card generation | ✅ Implemented | `FactorCard` dataclass in `audit.py`. |
| Lineage Table | ✅ Implemented | `LineageTable` class with append-only semantics. |
| Example cards (`sample_momentum`, `sample_mean_rev`) | ✅ Placeholder | Generated from synthetic dry-run. |
| Real factor cards from DeepSeek | ⏳ Pending | `REAL_DEEPSEEK_RUN_PENDING` |
| Full lineage on real A-share data | ⏳ Pending | `REAL_A_SHARE_DATA_PENDING` |

**Label**: `PLACEHOLDER_RESULT` — The Factor Cards and Lineage Table are structurally complete and validated with mock data, but they contain only sample/synthetic factors. Real cards will be produced after the DeepSeek API run and real A-share data integration. `REAL_DEEPSEEK_RUN_PENDING`.
