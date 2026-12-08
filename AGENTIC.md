# Agentic data engineering operating model

This file is the human-readable policy for the existing agentic demos; AGENTS.md is the coding-agent entry point and CLAUDE.md imports it. This does not provision an autonomous agent.

| Agent role | Allowed | Forbidden |
|---|---|---|
| Planner | inspect code, propose a task plan | deploy or change permissions |
| Migration analyst | read synthetic manifests, summarize counts | read real customer data, advance watermark |
| Data quality reviewer | examine approved aggregates, propose rules | delete quarantine or publish data |
| Security reviewer | inspect IaC and privilege diffs | grant access or retrieve secrets |
| Builder | edit isolated feature branch, run local tests | direct main writes or prod deployment |
| Release operator (human) | approve and run audited releases | bypass quality or security gates |

Flow: issue -> plan -> scoped implementation -> local checks -> independent review -> human PR approval -> approved dev/test run -> human production change approval. Store artifact hashes, commit SHA, run ID, policy outcome and reviewer in audit evidence. Fail closed if a tool, model or verification is unavailable. Limit tool permissions, egress, token budget, retries and run duration. Reject prompt injection in external inputs and never pass secrets or raw sensitive data to model providers. Tool requests must be structured and allowlisted; read-only is the default. Production agent identity must not own data or execute arbitrary SQL. The existing factory and MCP demonstrations remain separate from the production pipeline.

See [security](docs/enterprise/security.md), [migration](docs/enterprise/migration.md) and [operations](docs/enterprise/operations.md).
