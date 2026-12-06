# Databricks notebook source
# MAGIC %md
# MAGIC # Financial data quality: managed MCP tools
# MAGIC Run after agentic_workflow has successfully generated its managed Delta tables. This notebook registers read-only analytical functions and verifies actual MCP discovery and invocation. It does not authorize publication or replace independent QA.

# COMMAND ----------
import json

schema = "workspace.finance_quality"
for table in ("bronze_prices", "silver_prices", "quarantine_prices", "gold_price_features"):
    if not spark.catalog.tableExists(f"{schema}.{table}"):
        raise RuntimeError(f"Missing {table}. Complete agentic_workflow first.")

# COMMAND ----------
spark.sql("""
CREATE OR REPLACE FUNCTION workspace.finance_quality.mcp_quarantine_count(
  reason_filter STRING COMMENT 'Exact quarantine reason, e.g. conflicting_observation'
)
RETURNS BIGINT
LANGUAGE SQL
READS SQL DATA
COMMENT 'Count quarantined synthetic financial observations for the supplied rejection reason. Read only.'
RETURN SELECT count(*) FROM workspace.finance_quality.quarantine_prices q
WHERE q.reason = reason_filter
""")
spark.sql("""
CREATE OR REPLACE FUNCTION workspace.finance_quality.mcp_symbol_metrics(
  ticker STRING COMMENT 'Synthetic instrument symbol such as SYN_A'
)
RETURNS STRING
LANGUAGE SQL
READS SQL DATA
COMMENT 'Return observation count, mean observed return and latest available trailing volatility as JSON. Synthetic data only.'
RETURN SELECT to_json(named_struct(
    'symbol', upper(trim(ticker)),
    'observations', count(*),
    'mean_daily_return', avg(g.daily_return),
    'latest_volatility', max_by(g.annualized_volatility_20d, g.trade_date)
  ), map('ignoreNullFields', 'false'))
FROM workspace.finance_quality.gold_price_features g
WHERE g.symbol = upper(trim(ticker))
""")
spark.sql("""
CREATE OR REPLACE FUNCTION workspace.finance_quality.mcp_layer_count(
  layer_name STRING COMMENT 'One of bronze, silver, quarantine, gold'
)
RETURNS BIGINT
LANGUAGE SQL
READS SQL DATA
COMMENT 'Return the row count for one permitted financial data layer. Unknown layers return null. Read only.'
RETURN SELECT CASE lower(trim(layer_name))
    WHEN 'bronze' THEN (SELECT count(*) FROM workspace.finance_quality.bronze_prices)
    WHEN 'silver' THEN (SELECT count(*) FROM workspace.finance_quality.silver_prices)
    WHEN 'quarantine' THEN (SELECT count(*) FROM workspace.finance_quality.quarantine_prices)
    WHEN 'gold' THEN (SELECT count(*) FROM workspace.finance_quality.gold_price_features)
    ELSE CAST(NULL AS BIGINT)
END
""")

# COMMAND ----------
# Direct SQL regression checks are separate from protocol checks.
assert spark.sql("SELECT workspace.finance_quality.mcp_quarantine_count('conflicting_observation') AS n").first().n == 2
for layer, expected in {"bronze": 198, "silver": 191, "quarantine": 6, "gold": 191}.items():
    actual = spark.sql("SELECT workspace.finance_quality.mcp_layer_count(:layer) AS n",
                       args={"layer": layer}).first().n
    assert actual == expected, (layer, actual, expected)
assert spark.sql("SELECT workspace.finance_quality.mcp_layer_count('unknown') AS n").first().n is None
metrics = json.loads(spark.sql("SELECT workspace.finance_quality.mcp_symbol_metrics('SYN_A') AS metrics").first().metrics)
assert metrics["symbol"] == "SYN_A" and metrics["observations"] == 32
print("SQL function regression checks passed.")

# COMMAND ----------
# MAGIC %pip install databricks-mcp "mcp>=1.24,<2"

# COMMAND ----------
dbutils.library.restartPython()

# COMMAND ----------
from databricks.sdk import WorkspaceClient
from databricks_mcp import DatabricksMCPClient
import json
from datetime import datetime, timezone
from pathlib import Path
import uuid

workspace = WorkspaceClient()
host = workspace.config.host.rstrip("/")
calls = [
    ("mcp_quarantine_count", {"reason_filter": "conflicting_observation"}),
    ("mcp_layer_count", {"layer_name": "silver"}),
    ("mcp_symbol_metrics", {"ticker": "SYN_A"}),
]
evidence = {"started_at": datetime.now(timezone.utc).isoformat(), "calls": [], "status": "BLOCKED"}
try:
    for name, args in calls:
        client = DatabricksMCPClient(
            server_url=f"{host}/api/2.0/mcp/functions/workspace/finance_quality/{name}",
            workspace_client=workspace,
        )
        tools = client.list_tools()
        if len(tools) != 1:
            raise RuntimeError(f"Expected exactly one tool for {name}, found {len(tools)}")
        tool = tools[0]
        if not set(args).issubset(tool.inputSchema.get("properties", {})):
            raise RuntimeError(f"Discovered input schema differs from expected arguments for {name}")
        result = client.call_tool(tool.name, arguments=args)
        if result.isError:
            raise RuntimeError(f"MCP tool returned an error: {name}")
        evidence["calls"].append({"function": name, "tool": tool.name,
                                  "arguments": args,
                                  "content": [block.model_dump(mode="json") for block in result.content]})
    evidence["status"] = "MCP_CALLS_COMPLETED"
except Exception as exc:
    # Avoid dumping full exception traces that could contain environment details.
    evidence["error_type"] = type(exc).__name__
    raise
finally:
    evidence["finished_at"] = datetime.now(timezone.utc).isoformat()
    folder = Path("/Volumes/workspace/default/finance/reports")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"mcp_{uuid.uuid4().hex}.json"
    path.write_text(json.dumps(evidence, indent=2, default=str))
    print(json.dumps(evidence, indent=2, default=str))
    print(f"MCP evidence: {path}")
