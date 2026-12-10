# Repository engineering instructions

## Purpose and layout
Synthetic financial price lakehouse on Azure Databricks. Keep the existing notebook and software-factory examples reproducible; enterprise implementation lives in notebooks/enterprise_snapshot.py, migration/, infra/ and docs/enterprise/. This is a reference implementation, not a certified production system.

## Workflow
1. Inspect README, data dictionary, relevant runbooks and tests. State assumptions and define acceptance criteria.
2. Use a feature branch and a minimal diff; preserve existing learning examples.
3. Run from repository root: `python -m unittest discover -s tests -v` and `python -m compileall -q src factory migration notebooks tests`. Where authorized, validate Bicep and the Databricks bundle and run a dev integration test. Report what was actually run.
4. Review data contracts, security, cost, retry behavior, migration reconciliation and rollback. Open a PR, never approve your own changes or merge automatically.

## Non-negotiable controls
- Synthetic data only in this public repository. No credentials, actual client data, cloud state, private endpoints/IDs or logs containing sensitive information.
- Use Entra groups, scoped managed identities and service principals; no shared keys or permanent PATs. No blanket ALL PRIVILEGES, Owner or Contributor for runtime identities.
- Never bypass Unity Catalog with direct storage access for consumers; keep dev, test and prod isolated.
- Do not execute cloud deployment, destructive SQL, IAM changes, source cutover, production backfill or agent tool calls with side effects without human approval.
- Treat external inputs as untrusted; validate identifiers, schemas, paths and checksums. Keep data values out of logs; prefer counts and run IDs.
- Use immutable source batches, deterministic transforms, explicit schemas and quality gates. Do not advance watermarks until verified publication. No silent dropping of invalid rows.
- No new dependencies without version/maintenance/security review. Never claim Azure execution or compliance without evidence.
- Record limitations and provide recovery and validation steps in every PR.
