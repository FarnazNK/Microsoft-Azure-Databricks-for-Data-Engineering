# Enterprise Azure financial lakehouse — learning path

Status: reference implementation; no Azure subscription, workspace, deployment or compliance evidence has been verified. Existing synthetic financial sample remains the baseline. Start in a sandbox and use a budget. The goal is repeatable engineering and evidence, not a claim of production readiness.

## Target design
```mermaid
flowchart LR
  S[Legacy SQL / files] --> A[Azure Data Factory]
  A --> L[ADLS Gen2 landing]
  L --> B[Bronze managed Delta]
  B --> C[Silver validated Delta]
  B --> Q[Restricted quarantine]
  C --> G[Gold features]
  G --> P[Published Gold view / BI]
  U[Unity Catalog + Entra] -. governance .-> B
  U -. governance .-> P
  M[Azure Monitor / job alerts] -. monitoring .-> A
  M -. monitoring .-> G
```

## Learn in order
1. [Azure setup](azure-setup.md): subscription, resource groups, private connectivity, storage, access connector, ADF, workspace, metastore and job identity.
2. [Security](security.md): Azure RBAC vs Unity Catalog, least privilege, secrets, network controls and negative access tests.
3. [Migration](migration.md): inventory, full load, incremental/CDC, reconciliation, cutover and rollback.
4. [Deployment](deployment.md): bundle, managed tables and dev/test/prod promotion.
5. [Operations](operations.md): monitoring, incident response, recovery, costs and readiness checklist.
6. [Incremental CDC lab](cdc-lab.md) and [release checklist](release-checklist.md).
7. [Agent policy](../../AGENTIC.md): human approval and limited tools.

## What's implemented here
- Bicep foundation for private ADLS (landing and managed containers), Access Connector and Data Factory, using an existing private endpoint subnet and DNS zones. Workspace/UC/ADF linked services and private runtime configuration are manual prerequisites.
- A local manifest utility with tests for immutable synthetic CSV batches.
- A Databricks notebook for versioned full-snapshot data with quality gates before publishing a manifest row and a consumer view.
- Declarative Automation Bundle targeting dev, test and prod. Requires provisioned workspace, runtime service principal, schemas and volume; no automated deployment.
- Runbooks and agent guardrails. An ordered synthetic outbox CDC lab, ADF Copy template and manual OIDC deployment workflow are included. Native CDC, automated orchestration, DR and live security tests remain next steps.

## Enterprise readiness evidence
Capture a deployment plan, approved grants, negative access tests, two repeatable dev runs, reconciliation, induced failure and recovery test, cost estimate, restore exercise, cutover signoff and business owner acceptance. Keep real logs and identifiers in an internal system, not GitHub.
