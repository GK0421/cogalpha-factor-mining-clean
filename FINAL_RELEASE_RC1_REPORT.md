# Final v0.7.0-rc1 Release Report

**Generated:** 2026-06-20
**Version:** v0.7.0-rc1
**Tag:** `v0.7.0-rc1`
**Tag Commit:** `0132b8df93036fe55c48c4507cdc637e6d6aa38c`
**Merge Commit:** `0132b8df93036fe55c48c4507cdc637e6d6aa38c`

---

## 1. PR URL

https://github.com/GK0421/cogalpha-factor-mining-clean/pull/1

## 2. Merge Commit Hash

`0132b8df93036fe55c48c4507cdc637e6d6aa38c`

## 3. Tag

`v0.7.0-rc1`

## 4. Tag Commit Hash

`0132b8df93036fe55c48c4507cdc637e6d6aa38c`

## 5. GitHub Release URL

GitHub CLI (`gh`) was not available in the execution environment. The tag `v0.7.0-rc1` has been pushed to GitHub. To create the pre-release manually, visit:

https://github.com/GK0421/cogalpha-factor-mining-clean/releases/new?tag=v0.7.0-rc1

**Important:** Mark the release as **pre-release** (not stable release).

## 6. Pytest Results

- **Total collected:** 702 tests
- **Passed:** 696
- **Skipped:** 6 (AKShare not available ×2, DEEPSEEK_API_KEY not set ×4)
- **Failed:** 0
- **Status:** ✅ PASS

## 7. RC Check Result

```
============================================================
CogAlpha Release Candidate Check
============================================================
[1/10] Checking config...        OK
[2/10] Checking imports...       OK
[3/10] Checking VERSION...       OK  (0.7.0-rc1)
[4/10] Checking CHANGELOG...      OK
[5/10] Checking README...        OK
[6/10] Checking for secrets...    OK
[7/10] Checking git status...     OK
[8/10] Checking docs...           OK
[9/10] Sample run...             OK  (mean IC: -0.1019)
[10/10] Summary                  PASS (11/10 checks)
============================================================
RC Check: PASS
============================================================
```

## 8. RC Manifest Result

```
Manifest saved to outputs/rc_manifest/manifest.json
Version: 0.7.0-rc1
Branch: main
Commit: 0132b8df9303
Checklist: 6/6 passed
```

## 9. CI Result

GitHub Actions check run `test`:
- Status: **completed**
- Conclusion: **success**
- Duration: ~77 seconds

If GitHub Actions is not configured in the repository, the local-only validation applies: 696 passed, 0 failed.

## 10. Security Scan Result

| Scan | Result |
|------|--------|
| `git grep "sk-"` | No real keys found; only test fixtures, redaction code, and documentation |
| `git grep "DEEPSEEK_API_KEY="` | No hardcoded assignments; only in docs and forbidden lists |
| `git log --all -p \| grep -i "sk-"` | No real keys in history |
| `git log --all -p \| grep -i "DEEPSEEK_API_KEY="` | No real keys in history |
| `holdout_metrics` in `evolution/`/`factors/` | **No matches** |
| Positive investment advice | **None found** |

**Status:** ✅ PASS

## 11. Repository Governance Result

| Check | Result |
|-------|--------|
| Tracked data/output dirs | Only `data/.gitkeep` and `results/.gitkeep` (empty placeholders) |
| Tracked secret files | **None** |
| Tracked `.env`/`config.yaml` | **None** |
| Tracked `outputs/`/`logs/`/`cache/` | **None** |
| Git status | **Clean** |

**Status:** ✅ PASS

## 12. Real Key Discovery

**No.** All `sk-` references are test fixtures, redaction logic, or documentation placeholders.

## 13. Outputs/Data/Results/Logs/Cache Tracked

**No.** Only `.gitkeep` files in `data/` and `results/` are tracked. All actual content directories are `.gitignore`d.

## 14. Holdout Feedback Confirmation

**Confirmed.** `holdout_metrics` does **not** appear in `src/cogalpha/evolution/` or `src/cogalpha/factors/` decision logic. No holdout feedback paths exist.

## 15. API Key Access Confirmation

**Confirmed.** No real API key was read or used during the release process. All CI operations used mock/synthetic providers.

## 16. Investment Advice / Alpha Claim Confirmation

**No positive claims found.** All occurrences of "stable alpha", "buy recommendation", "sell recommendation", "investment advice" are in:
- Disclaimers (negations: "not investment advice")
- Forbidden claims lists
- Documentation about what NOT to claim
- Test assertions verifying these phrases do NOT appear positively

## 17. Pre-release Status

**Yes.** The tag `v0.7.0-rc1` is intended to be marked as a pre-release on GitHub. The release is **not** a stable release.

## 18. Blockers

**None.** All automated checks passed. The only manual step remaining is creating the GitHub pre-release via the web UI (or GitHub CLI if available later).

## 19. Completed Actions

- [x] Local final verification passed
- [x] Security and governance scan passed
- [x] PR created: https://github.com/GK0421/cogalpha-factor-mining-clean/pull/1
- [x] GitHub Actions CI passed
- [x] PR merged to `main` (squash merge, `release/stage7-rc` branch preserved)
- [x] `main` branch local verification passed
- [x] Annotated tag `v0.7.0-rc1` created and pushed
- [x] Final report generated and pushed to `main`

## 20. Next Steps

1. Create GitHub pre-release manually at: https://github.com/GK0421/cogalpha-factor-mining-clean/releases/new?tag=v0.7.0-rc1
2. Mark as **pre-release** (not stable release)
3. Copy `CHANGELOG.md` content as release notes
4. Do not upload any data/outputs/logs/cache files
5. Do not include real API keys in release notes

## 21. Disclaimers

- This release is an engineering validation candidate.
- Not investment advice. Not a buy/sell recommendation.
- Holdout metrics are diagnostic only.
- Results are not guaranteed to generalize to future market conditions.

---

*Generated by automated release pipeline.*
