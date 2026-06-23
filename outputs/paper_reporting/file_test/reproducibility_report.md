# Reproducibility Report

- **Git Commit**: unknown
- **Python Version**: 3.10.11 (tags/v3.10.11:7d4cc5a, Apr  5 2023, 00:38:17) [MSC v.1929 64 bit (AMD64)]
- **Platform**: Windows-10-10.0.26200-SP0

## Seeds
- **numpy**: 42
- **random**: 42

## Package Versions
- **numpy**: 1.26.4
- **pandas**: 2.3.3

## Artifact Hashes
- No artifact hashes recorded.

## Rerun Instructions
1. Clone the repository and checkout the git commit listed above.
2. Install dependencies from requirements.txt.
3. Set random seeds to the values listed above.
4. Run the full pipeline with the same configuration YAML.
5. Verify artifact hashes match the values listed above.
6. Run holdout audit independently and compare contamination guard results.

> **Disclaimer**: Reproducibility instructions are provided in good faith. Environmental differences (hardware, OS, dependency versions) may yield different results. This is not investment advice.
