# Real Execution Blockers Report

> Generated: 2026-06-20
> CogAlpha v0.7.0-rc1

---

## Environment Baseline (Passed)

| Check | Status | Detail |
|-------|--------|--------|
| Python version | ✅ PASS | 3.10.11 |
| pytest | ✅ PASS | All tests passed; 6 skipped (expected) |
| rc-check | ✅ PASS | 10/10 checks |
| rc-manifest | ✅ PASS | 6/6 checklist, commit 2388307c9ac0 |
| AKShare availability | ✅ PASS | Version 1.18.64 installed |

---

## Blocker 1: DEEPSEEK_API_KEY Not Set

**Status**: 🔴 BLOCKING

**Verification command**:
```python
import os
print('DEEPSEEK_API_KEY_SET=', bool(os.environ.get('DEEPSEEK_API_KEY')))
```

**Result**: `DEEPSEEK_API_KEY_SET= False`

**Impact**: All real DeepSeek execution steps are blocked:
- Step 4: Real DeepSeek dry-run (can run without key, but pointless for real results)
- Step 5: Real DeepSeek small-budget run (BLOCKED)
- Step 6: Real train-only evolution (BLOCKED)
- Step 7: Real train evaluation (BLOCKED if no evolution output)
- Step 8: Independent holdout audit (BLOCKED if no train output)

**Resolution**: User must set the key in the current CMD/PowerShell session:

```bat
set DEEPSEEK_API_KEY=sk-...
```

Or in PowerShell:

```powershell
$env:DEEPSEEK_API_KEY="sk-..."
```

**Important**: The key must be a **new key** (the old key was compromised in git history and must be revoked at https://platform.deepseek.com).

---

## Blocker 2: Real A-Share Data Not Yet Downloaded

**Status**: 🟡 PENDING (not yet attempted)

**Reason**: Blocked by blocker 1 per user instruction: "If any step fails, stop and do not proceed."

**What would happen if attempted**:
```bash
python -m cogalpha.cli download-data --config configs/real_data.example.yaml
```

AKShare is available (v1.18.64), so data download is likely to succeed. However, per the user's rule, we do not proceed until all preceding steps pass.

**Resolution**: After blocker 1 is resolved, execute the download command.

---

## Current State of paper_project

All files in `paper_project/` remain as `SYNTHETIC / MOCK / PLACEHOLDER`. No real results have been generated yet.

---

## Next Steps (Once Blockers Resolved)

1. User sets `DEEPSEEK_API_KEY` in the current session.
2. Re-run Key verification: `DEEPSEEK_API_KEY_SET= True`.
3. Download real A-share data via AKShare.
4. Run DeepSeek dry-run (step 4).
5. Run small-budget DeepSeek real call (step 5, max_calls=5).
6. Run train-only evolution (step 6, max_generations=3, max_llm_calls=50).
7. Run train evaluation (step 7).
8. Run independent holdout audit (step 8).
9. Update paper_project tables and manuscript.
10. Run safety scan.

---

## Safety Reminders

- Never print the real API key in any output.
- Never write the key to any file in this repository.
- `.env` must be in `.gitignore`.
- `configs/*.local.yaml` must be in `.gitignore`.
- Real data and outputs must not be committed to Git.
- Holdout results must not feed back to evolution.
