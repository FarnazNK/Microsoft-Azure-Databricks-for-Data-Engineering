# Managed MCP integration

The Model Context Protocol (MCP) provides an interoperable way for AI clients to discover and invoke tools. This project adds a read-only tool layer over the existing financial data pipeline.

## Run

1. Complete and verify `notebooks/agentic_workflow.py` first.
2. Enable Managed MCP Servers in workspace Previews if the option is available. The workspace endpoint requires this preview and appropriate Unity Catalog permissions.
3. Run `notebooks/mcp_tools.py`. It registers three SQL functions in the dedicated `workspace.finance_quality` schema, tests the functions with SQL, and attempts MCP tool discovery and invocation with the Databricks SDK using workspace authentication.
4. Inspect the SQL test output and the generated MCP evidence JSON under the finance volume's reports directory. No credentials or host URLs should be committed.

| Tool | Purpose |
|---|---|
| mcp_quarantine_count | Count rejected observations for a specified reason |
| mcp_layer_count | Count records in one of four explicitly allowed layers |
| mcp_symbol_metrics | Retrieve return and volatility summaries for one synthetic instrument |

The native MCP endpoint follows the pattern `https://<workspace-host>/api/2.0/mcp/functions/workspace/finance_quality/<function-name>`. The client discovers actual tool names and input schemas before calling. Direct SQL assertions test numerical results; the MCP smoke checks test discovery, input-schema compatibility and successful invocation, and record returned content for inspection.

## Security and limitations

No arbitrary SQL, write operation, secrets or trade execution are exposed through these functions. Access is controlled through Unity Catalog and workspace authentication. Grant EXECUTE only to intended identities and use a dedicated schema; do not expose private data through owner-privileged functions. The underlying demo uses synthetic observations. MCP outputs are diagnostic, not proof of pipeline approval.

The original multi-role orchestration is unchanged. Its data engineer, QA and reviewer currently call local allowlisted functions. Once the MCP smoke test succeeds, the next step is to supply these MCP tools to a tool-calling reviewer and compare MCP results against deterministic validation evidence. MCP does not replace the approval gate.

Free Edition is quota-limited and workspace preview or authentication availability may vary. If managed MCP is unavailable, do not purchase a subscription just to run this demo; a local custom MCP server is an alternative.

Status: source committed, not yet verified in a hosted workspace. No hosted MCP execution or agent-tool integration is claimed.

References: [MCP overview](https://docs.databricks.com/aws/en/agents/mcp-tools), [Python MCP client](https://docs.databricks.com/aws/en/agents/custom-agents/use-mcp-tools), [Free Edition limits](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations).
