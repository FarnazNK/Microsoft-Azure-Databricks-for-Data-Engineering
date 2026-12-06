# Synthetic sample data

- `prices.csv`: 198 input records, including 192 baseline observations across six fictional instruments and 32 weekday dates, plus six deliberately injected anomalies.
- `instruments.csv`: six fictional instrument symbols, sectors and currencies. This is a simple reference lookup, not a cross-vendor security master.

| Field | Meaning |
|---|---|
| trade_date | ISO date (one deliberate invalid value) |
| symbol | Fictional instrument identifier |
| close | Simulated closing price in USD |
| volume | Simulated integer trading volume |
| source | Synthetic source label |

Anomalies: one exact duplicate, one unknown symbol, one negative price, one malformed date, one negative volume, and one conflicting observation for an existing symbol/date. Expected Silver output: 191 rows; quarantine: 6 rows; exact duplicates removed: 1. Both otherwise valid conflicting observations are quarantined. These are expected counts, not measured Databricks results.

The numbers follow deterministic trigonometric price patterns with simulated volumes. No real market or personal data is included. Dates represent weekdays rather than a verified exchange calendar. The data are intended only for testing ETL and data quality logic.
