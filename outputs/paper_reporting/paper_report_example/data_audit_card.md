# Data Quality Audit Card

- **Data Source**: synthetic
- **Train Period**: 2011-01-01 to 2019-12-31
- **Holdout Period**: 2020-01-01 to 2020-12-31
- **Symbols Count**: 50
- **Observations Count**: 3000
- **Missing Rate**: 0.0
- **Schema Valid**: True

## Cleaning Steps
- Forward returns computed with horizons=(5,).
- Winsorization applied at 1st and 99th percentiles.
- Schema validation against PanelSchemaValidator.

## Quality Issues
- Synthetic data does not capture market microstructure.
- Survivorship bias not modeled.
- Transaction costs and market impact ignored.

> **Disclaimer**: Data quality descriptions are for transparency only. They do not validate the economic meaning of factors or guarantee predictive power. This is not investment advice.
