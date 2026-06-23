# CogAlpha Factor Mining Research Pipeline

![Status](https://img.shields.io/badge/Status-Research%20Strong%20%2F%20Production%20Reject-red)

**One-sentence conclusion:** Strong research-stage alpha discovery, but not production-ready under institutional constraints.

---

## What This Repository Contains

- Factor mining pipeline for China A-share equity research
- No-leak validation methodology and audit reports
- Dynamic portfolio-of-portfolios research framework
- Production reality check with institutional constraints
- Final rejection evidence and archive

## What This Repository Does NOT Contain

- Raw market data (not included; users must provide their own licensed data)
- API keys or credentials
- Tradable strategy recommendations
- Investment advice
- Production deployment configurations

## Key Results

| Metric | Value | Context |
|--------|-------|---------|
| Research Sharpe (Stage19) | 3.89 | Decile-based, no-cost, research-only |
| Research Sharpe (Stage20) | 3.34 | Rolling optimization, research-only |
| Production Sharpe (30bps) | **0.66** | Fixed-N=200, long-short, turnover-proportional cost |
| Alpha Quality Score | 71.2 / 100 | Research Strong, below production threshold (85) |
| Final Status | **REJECT_PRODUCTION** | Not suitable for live trading |

## Important Caveat

**Research portfolios are NOT production portfolios.** The Stage19/20 high Sharpe ratios come from decile-based research portfolios (~400 stocks per leg) with no transaction costs. When translated to a fixed-N=200 tradable portfolio with institutional trading costs, the Sharpe drops to 0.66 — far below the minimum production threshold of 1.5.

## Reproducibility

- Python scripts for the research pipeline are retained
- Methodology reports and audit documents are retained
- Original market data is **not** included
- Users must provide their own licensed market data (e.g., Tushare, TEJ, or similar)

## Security

- No credentials or API keys in the repository
- No `.env` files
- No raw parquet data files
- All paths are sanitized for public export

## License

License not specified.

## Disclaimer

**This is a research artifact, not financial advice or a trading recommendation.**

The results presented here are from a research pipeline and do not constitute investment advice, a trading strategy, or a guarantee of future performance. The project explicitly **rejects production deployment** and **does not allow live trading** based on these findings.

---

*Archive Date: 2026-06-23*
*Stage: 21.7 Final Archive*
*Status: Research Strong / Production Reject*
