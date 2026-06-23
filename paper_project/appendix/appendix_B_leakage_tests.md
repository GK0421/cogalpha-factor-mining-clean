# Appendix B: Leakage Detection and Contamination Guard Framework

## 1. Temporal Truncation Leakage Test

**Objective**: Ensure that the factor function operates only on historical data within the evaluation window and does not access future rows.

**Method**: For each factor, the input DataFrame is truncated at the evaluation date. The factor function is then called on this truncated DataFrame. The test passes if the output is deterministic and does not raise errors due to missing future columns or rows. The truncated DataFrame must exclude any data beyond the current evaluation timestamp.

**Implementation**: The `TemporalTruncationGuard` class in `leakage.py` simulates a rolling window by masking all rows with `date > evaluation_date`. The factor is expected to produce a valid `pd.Series` of the same length as the truncated DataFrame.

**Current Status**: Framework implemented. Validation on real A-share data pending (`REAL_A_SHARE_DATA_PENDING`).

## 2. Static Forbidden Pattern Scan

**Objective**: Prevent the literal inclusion of leakage-related variable names in factor source code.

**Method**: A regular expression scan searches the raw source code of each generated factor for the following forbidden strings:

```python
FORBIDDEN_PATTERNS = [
    "forward_return",
    "test_metrics",
    "holdout_metrics",
    "rank_score",
]
```

If any pattern is found, the factor is immediately rejected with a `LEAKAGE_DETECTED` status.

**Implementation**: `StaticPatternScanner` in `leakage.py` performs a case-sensitive substring search. This is a fast, first-line defense.

**Current Status**: ✅ Implemented. Tested on sample factors.

## 3. Forward-Return Input Sanitization

**Objective**: Ensure that the DataFrame passed to the factor function during training does not contain the target variable (`forward_return`).

**Method**: Before invoking the factor function, the training pipeline explicitly drops any column whose name contains or matches `forward_return`. The factor is then called on the sanitized DataFrame. If the factor attempts to reference a missing `forward_return` column, it will raise a `KeyError`, which is caught and logged as a leakage attempt.

**Implementation**: `InputSanitizer` in `leakage.py` drops target columns before the factor call.

**Current Status**: ✅ Implemented. Tested with synthetic data (`SYNTHETIC_DATA`).

## 4. Code AST Walk (Abstract Syntax Tree Analysis)

**Objective**: Perform a deeper, syntactic check beyond simple string matching to detect programmatic attempts to access forbidden data.

**Method**: The source code of each factor is parsed into an AST using Python's `ast` module. A custom visitor (`ForbiddenNodeVisitor`) traverses the tree and flags:

- `Name` or `Attribute` nodes referencing forbidden identifiers.
- `Call` nodes that invoke functions known to load external data (e.g., `pd.read_csv`, `open`, `requests.get`).
- `Import` or `ImportFrom` nodes that introduce non-standard modules.

This catches obfuscated access patterns (e.g., `getattr(df, "forward_return")`) that static string scanning might miss.

**Implementation**: `ASTLeakageChecker` in `leakage.py`. Tested on sample factors.

**Current Status**: ✅ Implemented. Ready for real factor evaluation.

## 5. Train/Holdout Boundary Enforcement

**Objective**: Guarantee that the holdout evaluation period is strictly disjoint from the training period and that no training-phase information (such as iterative refinement based on test metrics) leaks into the holdout assessment.

**Method**: The `HoldoutContract` class enforces the following rules:

- `train_end_date < holdout_start_date` (strict separation).
- No factor generated or modified after viewing holdout metrics is allowed to enter the holdout evaluation.
- The holdout evaluator receives a **frozen factor library** (read-only snapshot) generated during the training phase only.
- No feedback arrow exists from holdout results back to the training pipeline (no-feedback protocol).

**Implementation**: `HoldoutContract` validates date ordering at runtime. The `HoldoutEvaluator` operates on a deep-copied, immutable factor library.

**Current Status**: ✅ Implemented. Validated with mock dates. Real boundary enforcement pending (`REAL_A_SHARE_DATA_PENDING`).

## 6. Current Status Summary

| Leakage Guard | Implementation | Test Status | Real Data Status |
|---------------|----------------|-------------|------------------|
| Temporal Truncation | ✅ `TemporalTruncationGuard` | ✅ pytest pass | ⏳ `REAL_A_SHARE_DATA_PENDING` |
| Static Pattern Scan | ✅ `StaticPatternScanner` | ✅ pytest pass | ✅ Ready |
| Forward-Return Sanitization | ✅ `InputSanitizer` | ✅ pytest pass | ⏳ `REAL_A_SHARE_DATA_PENDING` |
| AST Walk | ✅ `ASTLeakageChecker` | ✅ pytest pass | ✅ Ready |
| Train/Holdout Boundary | ✅ `HoldoutContract` | ✅ rc-check 10/10 PASS | ⏳ `REAL_A_SHARE_DATA_PENDING` |

**Label**: `MOCK_EVOLUTION` — The leakage detection framework is fully engineered and unit-tested, but its effectiveness on real A-share data remains to be demonstrated. `REAL_A_SHARE_DATA_PENDING`.
