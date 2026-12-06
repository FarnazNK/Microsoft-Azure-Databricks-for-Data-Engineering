# Azure Databricks — financial data engineering

A small, reproducible PySpark and Delta Lake example for processing synthetic daily equity prices. This is a learning/portfolio project, not a production investment system.

## Architecture

CSV landing data → Bronze Delta table → Silver validated prices + quarantine → Gold daily returns and rolling volatility.

- Explicit schemas and source metadata at ingestion.
- Exact duplicate removal; conflicting observations for the same ticker and date are quarantined.
- Invalid dates, unknown symbols and invalid prices or volumes are quarantined.
- Window functions calculate daily close-to-close returns and annualized trailing volatility.
- Full snapshot overwrites make repeated runs reproducible for the same input.

## Run on Azure Databricks

1. Clone this repository into a Databricks Git folder.
2. Create a writable Unity Catalog volume, or use an existing volume. Upload the files from `data/` to its landing directory.
3. Open `notebooks/financial_prices.py` as a Databricks source notebook. Attach compute with PySpark and Delta Lake.
4. Set the `landing_path` widget to the uploaded directory (for example, `/Volumes/main/default/finance/landing`), and `output_path` to a separate writable directory in the volume.
5. Run all cells. Inspect the Bronze, Silver, quarantine and Gold Delta datasets.

The input data are generated, fictional and not suitable for trading. The annualized volatility assumes 252 trading days and uses the most recent 20 observed returns; missing trading sessions are not independently verified. No corporate-action adjustment, security master, streaming ingestion, or production SLA is claimed. The notebook requires a Databricks runtime; it has not yet been executed on Azure.

See the data dictionary in `data/README.md`.

## Agentic extensions

- [Data-engineering agent workflow](docs/agentic-workflow.md)
- [Managed MCP integration](docs/mcp-integration.md)
- [Mini software factory and Git worktrees](docs/software-factory.md)

These are separate, bounded demonstrations. Hosted agent, MCP and software factory execution must be verified independently.
