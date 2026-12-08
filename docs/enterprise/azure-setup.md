# Azure setup lab

## 1. Prepare
In portal.azure.com choose an authorized sandbox subscription. Configure Cost Management budget alerts (not a hard spending cap), choose an approved region and naming scheme. Separate dev/test/prod resource groups, ideally separate subscriptions and workspaces for production. Use synthetic data only. Confirm quota, Databricks edition, regional network/serverless support and permissions with the platform owner.

## 2. Network and foundation
Have the network team create a VNet/private-endpoint subnet and private DNS zones privatelink.blob.core.windows.net and privatelink.dfs.core.windows.net, linked to the relevant client networks. The Bicep template consumes existing subnet and zone resource IDs. Both blob and dfs endpoints matter for ADLS. Provision ADF, storage and Databricks access connector using infra/azure/main.bicep.

From an authorized terminal, use Azure CLI login and explicitly select your sandbox subscription. Create a resource group, copy infra/azure/example.bicepparam to a local untracked file and replace placeholders. Review:
```sh
az bicep build --file infra/azure/main.bicep
az deployment group what-if --resource-group <sandbox-rg> --parameters infra/azure/local.bicepparam
# Only after platform approval:
az deployment group create --resource-group <sandbox-rg> --parameters infra/azure/local.bicepparam
```
Never run against a production subscription for learning. Deploying incurs costs. Template deployer needs resource creation and scoped role assignment rights; not the job runtime. Verify private DNS resolves storage endpoints to private IPs from the client; public access and shared-key auth are disabled. Upload from an authorized connected client with Entra credentials.

## 3. Workspace and Unity Catalog (manual)
Create an Azure Databricks workspace with Unity Catalog enabled in the same approved region; production network architecture must be reviewed (Private Link, no public access where supported, private compute connectivity, DNS and egress). For serverless use the workspace network connectivity configuration and approved managed private endpoints to storage where supported. Classic VNet-injected compute is an alternative requiring a job-compute change in the bundle. Do not make storage public to fix connectivity.

In Catalog Explorer, as authorized UC administrator:
1. Confirm metastore and workspace assignment; configure account-level Entra groups and workspace bindings for each environment.
2. Create storage credential for the template's Access Connector managed identity. Register the landing container as a read-only external location; create a separate external location for the managed container. Grant only bootstrap administrators creation privileges; restrict the locations to the intended workspace.
3. Create catalog finance_dev with managed storage rooted in the managed external location. Create schemas landing, bronze, silver, quarantine, gold, control. Create external volume finance_dev.landing.files in the landing external location, at a dedicated prefix (e.g. batches). No overlapping managed/external paths.
4. Add a Databricks service principal as workspace member and grant only the privileges in security.md. Configure distinct deploy and runtime identities. Repeat with isolated resources for test and prod.
5. Configure ADF managed VNet integration runtime and approved managed private endpoints to ADLS, or an approved self-hosted IR when needed. ADF's managed identity gets landing container write access from the template. Configure linked services using managed identity where supported; use Key Vault and approved private connectivity for legacy credentials if necessary. ADF network/runtime/linked services are not provisioned here.

## 4. Validation
From the intended runtime verify volume read, managed table creation/write, job execution, private connectivity and denied access for unprivileged identities. Do not relax security for a failed test. Use docs/enterprise/deployment.md next.

References: [managed identities](https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-storage/azure-managed-identities), [external locations](https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-storage/external-locations), [ADF integration runtimes](https://learn.microsoft.com/en-us/azure/data-factory/concepts-integration-runtime).
