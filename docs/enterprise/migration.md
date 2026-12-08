# Data migration: legacy sources to Azure

Migration is moving data and switching consumers safely. ETL is the repeatable process that transforms it after arrival.

| Stage | Deliverable | Exit gate |
|---|---|---|
| Discover | source inventory, owners, keys, types, volume, growth, SLA, dependencies, privacy classification | owner confirms scope |
| Assess | source-target mapping, decimal/date/timezone/NULL behavior, network, retention, RPO/RTO | architecture and security approval |
| Pilot | synthetic CSV snapshot and manifest | expected reconciliation |
| Historical load | ADF Copy activity, partitioned extracts to immutable landing batches | source and target counts/checksums |
| Incremental catch-up | CDC or watermark control, deletes and late updates handled | measured lag and no gaps |
| Parallel run | source/target business totals, samples, BI comparisons | business owner signoff |
| Cutover | final sync, freeze or controlled writes, switch consumer connection | smoke tests and rollback decision |
| Hypercare | daily reconciliation, alert monitoring, evidence | formal handover; old system retained per policy |

## Lab: reproducible full snapshot
From the repo root:
```sh
python migration/build_manifest.py data --batch-id pilot_001 --output /tmp/pilot_001_manifest.json
```
Use the generated manifest and two unchanged CSVs. Upload all three to the external volume's dedicated batch directory, naming the manifest manifest.json. Upload the manifest last. Use ADF or an authorized private-network uploader. No source credentials or real data are used. Notebook verifies byte hashes, row counts, schema and business rules before adding a published manifest row. Expected fixture: 198 raw = 1 duplicate + 6 quarantine + 191 silver; 191 Gold. Quarantine threshold must be explicitly approved (6/198 for this fixture). A batch ID must never be reused for different content. Full snapshot runs are serialized; a published batch is not overwritten.

## Real SQL Server migration design (not yet implemented)
- Use approved read-only source identity, ADF linked services and self-hosted IR on an approved network for on-premises SQL Server. For cloud private sources choose supported managed VNet IR/private endpoints. Test connectivity without opening public access.
- Create a mapping contract for each table (source, target, business key, data types, nullable fields, watermark/CDC offset, delete handling, owners, expected volumes, checks).
- Full load: take consistent source snapshot or capture CDC start offset before extraction; partition by stable keys and track per-partition counts; persist immutable raw batches and manifest with SHA-256, source snapshot/offset and extract time. Do not mark success just because copy activity succeeded.
- Incremental: use CDC log position where deletes and ordering matter; ensure retention covers migration. Otherwise use a reliable indexed updated timestamp plus tie-breaker key with overlap and deduplication. Capture upper bound first; copy between committed lower and captured upper bounds; handle timezone, equal timestamps and late updates. Watermark alone cannot detect hard deletes.
- Bronze append raw events with source ID, operation, offset, batch ID and ingestion time. Silver deduplicate by business key and deterministic event ordering; implement Delta MERGE for inserts/updates and explicit delete events. Recompute affected Gold features including subsequent return/rolling-window rows. Do not apply this snapshot notebook to arbitrary CDC events.
- Control table: pipeline_id, batch_id, lower_offset, upper_offset, source_snapshot, counts, checksums, status, commit/version, timestamps and error code. Commit offset only after quality and reconciliation succeed. Retry same immutable batch; serialize per source or use transactional fencing. Preserve quarantine and replay evidence.
- Reconcile row counts, distinct keys, nulls, duplicate and reject counts, min/max timestamps, currency/decimal sums and sample business records. Compare canonical hashes only with identical type/NULL/order/encoding rules. Thresholds require business signoff; failed batches do not publish.
- Cutover: freeze writes if approved or continue CDC until agreed lag, reconcile final offset, approve business/security evidence, switch consumers, smoke-test access and reports. Keep the old system read-only and retained. If failed, route consumers back, replay any target-only writes under an approved plan, restore source authority and document recovery. Do not delete the legacy system until retention and signoff.

References: [ADF migration](https://learn.microsoft.com/en-us/azure/data-factory/data-migration-guidance-overview), [incremental copy](https://learn.microsoft.com/en-us/azure/data-factory/tutorial-incremental-copy-multiple-tables-portal).
