# Azure Databricks — financial data engineering

A small, reproducible PySpark and Delta Lake example for processing synthetic daily equity prices. This is a learning/portfolio project, not a production investment system.

## Enterprise Azure learning path

Start with the [enterprise guide](docs/enterprise/README.md). The new reference implementation includes an Azure Bicep foundation, immutable snapshot manifests, governed Delta tables, a Databricks job bundle, security and migration runbooks, and shared AI agent instructions.

- [Azure setup](docs/enterprise/azure-setup.md) · [Security and permissions](docs/enterprise/security.md)
- [Data migration](docs/enterprise/migration.md) · [Deployment](docs/enterprise/deployment.md) · [Operations and recovery](docs/enterprise/operations.md)
- [AGENTS.md](AGENTS.md) · [CLAUDE.md](CLAUDE.md) · [AGENTIC.md](AGENTIC.md)

Status: no live Azure deployment or cloud execution verified. A bounded ordered-outbox CDC lab and ADF Copy template are included; native CDC, full private workspace/runtime setup, production deployment and DR require live configuration and validation. Only synthetic data belongs in this public repository.

- [Incremental migration and ADF lab](docs/enterprise/cdc-lab.md)
- [GitHub Actions CI](.github/workflows/enterprise-ci.yml) · [Manual OIDC deployment](.github/workflows/enterprise-deploy.yml)
- [Release checklist](docs/enterprise/release-checklist.md) · [Security configuration](security/README.md)

## Architecture

CSV landing data → Bronze Delta table → Silver validated prices + quarantine → Gold daily returns and rolling volatility.

- Explicit schemas and source metadata at ingestion.
- Exact duplicate removal; conflicting observations for the same ticker and date are quarantined.
- Invalid dates, unknown symbols and invalid prices or volumes are quarantined.
- Window functions calculate daily close-to-close returns and annualized trailing volatility.
- Full snapshot overwrites make repeated runs reproducible for the same input in the original learning notebook. The enterprise notebook uses separate batch-tagged managed tables with a publication gate.

## Run the original lab on Azure Databricks

1. Clone this repository into a Databricks Git folder.
2. Create a writable Unity Catalog volume, or use an existing volume. Upload the files from `data/` to its landing directory.
3. Open `notebooks/financial_prices.py` as a Databricks source notebook. Attach compute with PySpark and Delta Lake.
4. Set the `landing_path` widget to the uploaded directory (for example, `/Volumes/main/default/finance/landing`), and `output_path` to a separate writable directory in the volume.
5. Run all cells. Inspect the Bronze, Silver, quarantine and Gold Delta datasets.

The input data are generated, fictional and not suitable for trading. The annualized volatility assumes 252 trading days and uses the most recent 20 observed returns; missing trading sessions are not independently verified. No corporate-action adjustment, security master, streaming ingestion, or production SLA is claimed. The notebook requires a Databricks runtime; it has not yet been executed on Azure.

See the data dictionary in `data/README.md`.

## Local tests

```sh
python -m unittest discover -s tests -v
python -m compileall -q src factory migration notebooks tests
```

## Agentic extensions

- [Data-engineering agent workflow](docs/agentic-workflow.md)
- [Managed MCP integration](docs/mcp-integration.md)
- [Mini software factory and Git worktrees](docs/software-factory.md)

These are separate, bounded demonstrations. Hosted agent, MCP and software factory execution must be verified independently.
