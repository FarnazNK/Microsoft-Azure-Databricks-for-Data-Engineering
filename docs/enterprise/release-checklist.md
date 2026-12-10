# Release and Azure onboarding checklist

## Before provisioning anything
Use a sandbox subscription and synthetic data. Budget alerts are not a spending cap. The repository does not create a cloud account or authorize charges.

## GitHub CI and manual release
Enterprise CI runs on PRs and pushes, with read-only permissions and pinned checkout. It runs Python unit tests, syntax compilation, a manifest exercise and Bicep compilation. A successful build is not proof of live Azure functionality.

The approved deployment workflow is manual, main-only, and deploys the bundle without running a job. Before using it, repository administrators must:
- Protect main with required CI and independent review. Configure dev/test/prod GitHub environments with branch restrictions and required human approval wherever supported; if production protection is unavailable do not enable production deployment.
- Configure distinct deployment service principals and federation policies for each GitHub environment. Use an exact repository/environment OIDC subject and approved issuer/audience per Databricks documentation. Avoid broad repository wildcard policies. Restrict job run-as impersonation.
- In each environment define DATABRICKS_HOST, DATABRICKS_CLIENT_ID, DATABRICKS_RUNTIME_PRINCIPAL, DATABRICKS_CLI_VERSION (numeric release version), DATABRICKS_CLI_SHA256 (verified SHA-256 of the official Linux amd64 ZIP). Do not commit those IDs or credentials. The workflow refuses absent CLI version/hash.
- GitHub-hosted runners need reachable workspace endpoints. For private-only workspaces adapt the workflow to a hardened ephemeral private-network runner restricted to trusted main deployments. Never expose private workspace networking to make CI work.
- Verify target workspace and catalog bindings before release; do not use production defaults in dev. The deployment workflow deliberately does not schedule, trigger or run data jobs.
- Review and validate in dev, promote the exact tested commit, then test and prod with independent approval. Set batch input to an existing verified landing batch. Quarantine threshold defaults to zero; fixture exceptions require separately approved parameters.

Reference: https://learn.microsoft.com/en-us/azure/databricks/dev-tools/auth/provider-github

## Evidence required for completion in a live environment
| Check | Evidence |
|---|---|
| Azure foundation | reviewed what-if, deployment ID, private DNS/connectivity test |
| Identity | scoped grants, separation of duties, negative access test |
| Historical migration | manifest, source-target reconciliation and quality gate |
| Incremental migration | consecutive windows, retry and rejection of missing offset |
| CI/CD | passing CI, environment approval, exact release SHA, bundle validation |
| Monitoring | delivered test alert, audit logs, owner/escalation |
| Recovery | documented restore and cutover rehearsal, measured RPO/RTO |

No live evidence is asserted in this repository. Record real evidence internally, not in the public Git repository.
