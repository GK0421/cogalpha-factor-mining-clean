# Model Card: LLM Abstraction Layer

- **Provider**: mock
- **Model**: mock-llm
- **Base URL**: N/A
- **Temperature**: 0.7
- **Max Tokens**: 2048
- **Max Concurrent Requests**: 5
- **Timeout**: 60s

## Description
Mock LLM provider for reproducibility testing. No API calls are made.

## Intended Use
Research prototyping and CI testing.

## Limitations
- LLM-generated factors may not be economically meaningful.
- Temperature and sampling randomness affect reproducibility.
- Model outputs are not validated for financial correctness.

## Ethical Considerations
- No personal data is used in factor generation.
- All data is synthetic or publicly available market data.
- No discriminatory features are intentionally engineered.

## Caveats
- Provider configurations may change between versions.
- API rate limits and costs were not modeled in this report.
- Switching providers may yield different factor populations.

> **Disclaimer**: This model card describes the interface, not the performance. No claims about alpha generation, outperformance, or predictive accuracy are made. This is not investment advice.
