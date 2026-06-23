# Appendix A: Prompt Templates and Hashing Protocol

## 1. Prompt Structure

Each LLM factor generation prompt follows a structured template composed of the following sections:

- **System Context**: Defines the role of the LLM as a quantitative factor researcher. Specifies the domain (China A-share market), the programming environment (Python with pandas/numpy), and the output format (a single Python function).
- **Data Dictionary**: Describes the available input columns and their semantics. For the A-share market, this typically includes `open`, `high`, `low`, `close`, `volume`, and derived fields. Crucially, the dictionary explicitly excludes any forward-looking or performance-related variables.
- **Task Description**: States the objective—e.g., generate a factor expression that captures a specific behavioral or structural anomaly.
- **Output Specification**: Requires the LLM to return a single Python function with the signature `def factor(df: pd.DataFrame) -> pd.Series`. The function must be self-contained and operate only on the provided DataFrame.
- **Constraints**: Enumerates the forbidden patterns (see Section 2) and the requirement for vectorized, pandas-compliant code.
- **Few-Shot Examples (Optional)**: In later generations, examples of previously accepted factors may be included to guide the LLM toward syntactically and semantically valid outputs.

## 2. Forbidden Patterns

To prevent data leakage and contamination, the following strings are **strictly prohibited** from appearing in any factor function input or prompt context:

| Forbidden Pattern | Rationale |
|-------------------|-----------|
| `forward_return` | Direct use of future price movement leaks the target variable into the feature. |
| `test_metrics` | Holdout performance metrics must not influence factor generation. |
| `holdout_metrics` | Same as above; holdout results are strictly out-of-sample. |
| `rank_score` | Selection score or ranking information must not be available during generation. |

These patterns are enforced at three levels: (1) prompt construction, (2) static code scanning, and (3) dynamic AST analysis (see Appendix B).

## 3. Prompt Example (Placeholder)

> **Note**: The following is a representative template with placeholder values. The actual prompts used in the live DeepSeek run will be archived after the real API execution.

```text
[SYSTEM]
You are a quantitative factor researcher. Generate a single Python function that computes a cross-sectional factor for the China A-share market.

[DATA_DICTIONARY]
Input DataFrame columns: {open, high, low, close, volume, ...}
Forbidden columns: {forward_return, test_metrics, holdout_metrics, rank_score}

[TASK]
Generate a factor that captures {BEHAVIORAL_ANOMALY_PLACEHOLDER}.

[OUTPUT]
Provide a single function: def factor(df: pd.DataFrame) -> pd.Series
Use only vectorized pandas operations. Do not use loops.

[CONSTRAINTS]
- Do not reference any forbidden columns.
- Do not use random numbers or external data sources.
- Function must be deterministic given the input DataFrame.
```

All current prompts are **mock / dry-run placeholders**. Real prompts will be generated after the DeepSeek API run is executed.

## 4. Prompt Hash Calculation (SHA-256)

Every prompt is hashed to ensure immutability and to create a verifiable audit trail. The hash is computed as follows:

```python
import hashlib

def compute_prompt_hash(prompt_text: str) -> str:
    """Compute SHA-256 hash of the prompt text."""
    return hashlib.sha256(prompt_text.encode("utf-8")).hexdigest()
```

The prompt text is normalized (stripped of leading/trailing whitespace) before hashing to ensure consistency. The resulting hash is stored in the corresponding Factor Card (Appendix C).

## 5. Response Hash Calculation

Similarly, the LLM response (the raw text containing the generated factor code) is hashed to preserve the exact output:

```python
def compute_response_hash(response_text: str) -> str:
    """Compute SHA-256 hash of the raw LLM response."""
    return hashlib.sha256(response_text.encode("utf-8")).hexdigest()
```

If the response is cleaned or parsed (e.g., extracting only the code block), the **raw, unmodified response** is the one hashed. A separate `cleaned_code_hash` may also be recorded for reference.

## 6. Current Status

| Item | Status | Note |
|------|--------|------|
| Prompt structure | ✅ Implemented | Template engine in `prompt_builder.py`. |
| Forbidden patterns | ✅ Implemented | Hard-coded list; enforced in prompt builder. |
| Prompt examples | ✅ Placeholder only | See Section 3 above. |
| Prompt hash | ✅ Implemented | SHA-256 utility tested. |
| Response hash | ✅ Implemented | SHA-256 utility tested. |
| Real prompt archive | ⏳ Pending | Real prompts to be generated after DeepSeek API run. |
| Real response archive | ⏳ Pending | Real responses to be archived after DeepSeek API run. |

**Label**: `MOCK_EVOLUTION` — All current prompts are synthetic placeholders. `REAL_DEEPSEEK_RUN_PENDING`.
