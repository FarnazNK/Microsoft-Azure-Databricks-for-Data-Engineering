# Deploy and run with Databricks Declarative Automation Bundles

The bundle deploys the enterprise full-snapshot notebook as a Lakeflow Job. It does not create the Azure workspace, catalog, schemas, external volume, service principals or ADF pipeline. Existing learning notebooks remain unchanged.

## Dev first
1. Complete Azure setup and security prerequisites. Upload the immutable pilot batch under /Volumes/finance_dev/landing/files/pilot_001 (manifest.json, prices.csv, instruments.csv). Grant runtime read access.
2. Install the current Databricks CLI, authenticate interactively to the authorized dev workspace using OAuth, and verify the selected identity. Production deployment should use workload identity federation rather than personal tokens.
3. Set target-specific variables using environment variables (do not commit workspace host or IDs):
```sh
export BUNDLE_VAR_workspace_host=https://<your-dev-workspace-host>
export BUNDLE_VAR_runtime_principal=<dev-service-principal-application-id>
export BUNDLE_VAR_batch_id=pilot_001
export BUNDLE_VAR_max_quarantine=6
databricks bundle validate -t dev
databricks bundle deploy -t dev
databricks bundle run -t dev finance_snapshot
```
Set real values, not the angle-bracket examples. Review warnings and actual job identity before running. All targets use serverless notebook tasks; if the region/network does not support serverless, adapt to a reviewed job cluster policy. The job is unscheduled and max_concurrent_runs=1; do not create a second writer for the same catalog. Timeout is 30 minutes. Keep prod deployment path team owned and restrict job management.

4. Check control.published_batches, gold.published_price_features and restricted quarantine. Expected synthetic reconciliation: 198 / 1 / 6 / 191 / 191. Verify table grants and run same batch again (should be a no-op with matching manifest). Inject a corrupt hash or over-threshold reject count in a new batch and confirm no publication.
5. Promote the same reviewed commit to test then prod with separate workspace hosts, catalog, runtime and deployment identities, data and approval gates. Do not use the lab quarantine threshold for production without owner approval; default is zero. Validate in each target; production path /Workspace/Shared/.bundle/... must be preapproved and ACL-restricted.

## CI/CD design
Local unit checks first; a GitHub PR check should run Python tests/compile, IaC lint and secret scanning. Configure GitHub environment protection, independent reviewers, least-privileged federated identities, and protected network runners if workspace is private. Validate bundle in target; deploy only from an approved release SHA after tests and what-if review. Never expose secrets to fork PRs. No automatic production deploy is included here.

Rollback code by deploying the last approved commit. Data rollback is separate: choose last good published snapshot, change consumer view under approval, reconcile and rerun with new batch ID if input changed. Never automatically VACUUM, DROP or destroy production resources.

References: [bundles](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/bundles/), [run identity](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/bundles/run-as).
