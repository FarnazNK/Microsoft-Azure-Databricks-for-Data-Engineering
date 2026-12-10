# Security, permissions and governance

Authentication answers who you are; authorization answers what you can do. Entra ID provides identities, Azure RBAC governs Azure resources and storage data-plane roles, and Unity Catalog governs Databricks data objects. Workspace and job permissions are separate. Azure Contributor does not automatically confer storage data access.

## Least privilege model
| Identity | Azure | Databricks |
|---|---|---|
| Platform provisioner | scoped deployment and role-assignment rights, time-bound | none unless separately approved |
| ADF managed identity | Storage Blob Data Contributor on landing container only | none |
| Databricks Access Connector | Storage Blob Data Reader on landing, Contributor on managed container | registered credential; not a human user |
| Bundle deploy principal | no storage access | workspace deployment path and job permissions; permission to use approved runtime principal |
| ETL runtime principal | no direct Azure storage role | USE CATALOG/SCHEMA, READ VOLUME; create tables in dedicated schemas and SELECT/MODIFY on required tables |
| BI consumers | no storage role | USE CATALOG, USE SCHEMA gold, SELECT published view only |
| Quarantine stewards | no direct storage | SELECT on restricted quarantine table only plus parent usage |
| AI agent | none by default | read only approved aggregate evidence, no raw data or write privileges |

The sample grants below are run by an authorized UC administrator after replacing placeholders with actual account-level principals. Repeat per environment. Do not grant catalog-level SELECT or broad raw storage access. Bootstrap owner remains a controlled group; the sample runtime can create and own its own tables, so for production pre-create objects and transfer ownership to a controlled group, then remove CREATE TABLE and grant only SELECT/MODIFY. Review view ownership/definer access to control manifests and Gold.
```sql
GRANT USE CATALOG ON CATALOG finance_dev TO `etl-dev`;
GRANT USE SCHEMA ON SCHEMA finance_dev.landing TO `etl-dev`;
GRANT READ VOLUME ON VOLUME finance_dev.landing.files TO `etl-dev`;
-- Repeat USE SCHEMA and CREATE TABLE for bronze, silver, quarantine, gold, control in sandbox.
GRANT USE SCHEMA ON SCHEMA finance_dev.bronze TO `etl-dev`;
GRANT CREATE TABLE ON SCHEMA finance_dev.bronze TO `etl-dev`;
-- A runtime-created view may require CREATE TABLE on gold; precreate for prod.
GRANT USE CATALOG ON CATALOG finance_dev TO `bi-dev`;
GRANT USE SCHEMA ON SCHEMA finance_dev.gold TO `bi-dev`;
-- Run after the view exists:
GRANT SELECT ON VIEW finance_dev.gold.published_price_features TO `bi-dev`;
```
Use the principal application ID for a service principal if required by the SQL interface. Do not grant the deployment principal runtime data access by default.

## Defense in depth
- Entra MFA/Conditional Access for users, PIM for admin roles, account groups not individuals; access reviews and separate break-glass procedure.
- Managed identities for ADF and storage; workload federation for CI/CD; Key Vault for unavoidable legacy secrets with rotation and restricted access. Never commit secrets or use DBFS mounts/shared storage keys.
- Private endpoints (blob and dfs), private DNS, approved ADF IR, Databricks network controls and restricted outbound traffic. Test from both approved and unapproved networks.
- Encryption in transit and at rest, customer-managed keys if policy requires, classification, retention and legal hold; use UC row filters, column masks and curated views where appropriate. Consider Purview for enterprise catalog/discovery.
- Audit Azure Activity Logs, storage diagnostics, Databricks audit system tables, job events, UC lineage and access changes. Export to controlled retention, alert and review. Avoid raw records in logs.
- GitHub rulesets: protect main, require PR, status checks and independent reviewer, restrict bypass, secret scanning/push protection if available, dependency review and immutable action pins; protected deployment environment with independent approval where supported. Public repository: synthetic data only.
- For regulated financial workloads obtain security/privacy/legal review, vendor licensing, data residency and retention decisions. No claim of regulatory compliance.

## Negative tests
Verify BI cannot read bronze/quarantine/base Gold or write data; ADF cannot access managed container; ETL cannot access another environment, assign roles or read secrets; unauthenticated/public storage access fails; deploy principal cannot query raw data; agent cannot execute mutations. Record principal, action, expected/actual result, time and reviewer. Remove unnecessary permissions rather than broadening them to make tests pass.
