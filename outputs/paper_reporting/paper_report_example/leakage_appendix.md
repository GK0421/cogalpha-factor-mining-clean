# Appendix: Leakage Control

- **Leakage Detector**: cogalpha.factors.leakage.LeakageDetector

## Detection Rules
- Future-return references in factor code (e.g., 'fwd_return', 'future').
- Look-ahead window exceeding forward horizon.
- Direct use of target variable in feature expression.
- Date-shift operations that align with future labels.

## Prevention Measures
- Static code analysis for forbidden identifiers.
- Sandboxed execution with restricted builtins.
- Post-execution metadata scan for target leakage.
- Quality checker rejection of factors with leakage_status='failed'.

> **Disclaimer**: Leakage controls are best-effort and not exhaustive. Independent verification of factor code is strongly encouraged. This appendix does not guarantee absence of data leakage. This is not investment advice.
