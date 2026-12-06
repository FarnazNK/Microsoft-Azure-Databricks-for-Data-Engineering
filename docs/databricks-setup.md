# Run the pipeline in Databricks

## Recommended: Databricks Free Edition

Use [Databricks Free Edition](https://www.databricks.com/try-databricks) for personal learning. It includes quota-limited serverless compute and default storage. It is not evidence of deployment into your own Azure subscription.

1. Sign up for Free Edition and open the workspace.
2. In Catalog Explorer, select a catalog and schema where you have permission to create a volume. Create a managed volume named `finance`.
3. In that volume, create a `landing` directory and upload `data/prices.csv` and `data/instruments.csv` from this repository.
4. Import `notebooks/financial_prices.py` as a source notebook into the workspace.
5. Select serverless compute and set the notebook widgets to the actual paths in your workspace, for example:
   - landing_path: /Volumes/workspace/default/finance/landing
   - output_path: /Volumes/workspace/default/finance/output
6. Run all cells and inspect the reconciliation and quarantine output.

Expected reconciliation (independently checked against the synthetic CSV, not yet a Spark execution result):

| Input | Duplicates removed | Quarantine | Silver | Gold |
|---:|---:|---:|---:|---:|
| 198 | 1 | 6 | 191 | 191 |

After a successful run, record the date, workspace edition, Spark runtime if available, printed counts, and quarantine breakdown in a new results file. Do not publish credentials, workspace IDs or private URLs.

## Optional: Azure Databricks in your own Azure subscription

[Microsoft's Azure Databricks trial instructions](https://learn.microsoft.com/en-us/azure/databricks/getting-started/free-trial) describe a 14-day DBU trial. An eligible Azure subscription is required; Azure compute, storage and other resources may incur charges. Do not assume the trial makes all infrastructure free.

If you choose this option, provision a workspace through the Azure portal with the trial pricing tier where eligible, use a writable Unity Catalog volume and follow the same notebook steps. Review costs, stop compute and remove unneeded resources when finished. Do not enable paid resources just to run this example.

[Free Edition documentation](https://learn.microsoft.com/en-us/azure/databricks/getting-started/free-edition) · [Free Edition limitations](https://learn.microsoft.com/en-us/azure/databricks/getting-started/free-edition-limitations)

Execution status: not yet run in a hosted Databricks workspace. No Azure resources have been provisioned.
