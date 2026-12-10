# Enterprise operations and readiness

## Monitoring
Define owners, escalation, and SLOs before scheduling. Example lab targets (not contractual): daily data freshness by agreed market cutoff; no unexpected rejects; no missing required source batches; 100% row reconciliation. Monitor ADF copy errors and duration, storage capacity, Databricks job status, quarantine rates, pipeline latency, Delta table history, compute costs and audit events. Route alerts to Azure Monitor/Log Analytics and an approved on-call destination; configure diagnostics and test alert delivery. Record batch ID, source offset, input/valid/reject counts, run ID, code commit and timing without raw records.

## Incident and recovery
Pause publication/ingestion if corruption or access issue is suspected; preserve logs and immutable batches. Identify last good published batch. Restrict impacted identities, notify owner/security, and restore consumers to validated prior snapshot via an approved view change. Re-run from immutable input with a new batch ID when correction changes content; do not erase prior audit rows. Delta retention/time travel is not a complete backup. Define RPO/RTO, storage redundancy, off-region copy where policy allows, IaC/state protection, UC metadata/grants recovery and secret recovery. Practice restore in a separate environment and measure actual RPO/RTO. Confirm source replay window exceeds worst outage.

## Cost and reliability
Use job/serverless compute with bounded timeout, concurrency and approved policies; avoid always-on clusters. Tag resources by owner/environment/cost center; configure budget and anomaly alerts; review storage retention, job sizes and egress. Budgets are not spending caps. Do not delete resources without checking shared dependencies/retention.

## Release evidence checklist
- [ ] Infrastructure plan reviewed; private connectivity verified; no credentials in Git.
- [ ] Identity/grant review and negative access tests passed.
- [ ] Unit and cloud integration tests; duplicate, invalid, late and schema-change cases.
- [ ] Repeat run, partial failure and replay tests; source reconciliation and business totals.
- [ ] CI/CD approvals, immutable release version, recovery procedure and known limitations.
- [ ] Monitoring/alert delivery and cost budget verified.
- [ ] Restore and cutover rehearsal, measured RTO/RPO, data owner and security signoff.

No boxes are pre-checked; this repository alone is not production certification.
