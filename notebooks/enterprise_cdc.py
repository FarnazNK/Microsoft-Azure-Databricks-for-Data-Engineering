# Databricks notebook source
# MAGIC %md
# MAGIC Ordered synthetic outbox CDC lab. Separate from the snapshot portfolio.
# MAGIC One authorized writer per catalog. State and checkpoint commit in one Delta MERGE.

# COMMAND ----------
import hashlib
import sys
import tempfile
from pathlib import Path
from delta.tables import DeltaTable
from pyspark.sql import functions as F

# Bundle sync includes migration/; notebook resides in notebooks/.
sys.path.insert(0, str(Path.cwd().parent))
from migration.cdc import read_events, replay

for key, default in [("catalog", "finance_dev"), ("lower", "0"), ("upper", "5")]:
    dbutils.widgets.text(key, default)
catalog = dbutils.widgets.get("catalog")
if catalog not in {"finance_dev", "finance_test", "finance_prod"}:
    raise ValueError("Unknown catalog")
lower, upper = (int(dbutils.widgets.get(k)) for k in ("lower", "upper"))
if not 0 <= lower < upper <= 2**63-1 or upper-lower > 100000:
    raise ValueError("Invalid window")
source = Path(f"/Volumes/{catalog}/landing/files/cdc/{lower}_{upper}/events.csv")
with source.open("rb") as stream:
    raw = stream.read(20*1024*1024+1)
if len(raw) > 20*1024*1024:
    raise ValueError("File too large")
digest = hashlib.sha256(raw).hexdigest()
with tempfile.TemporaryDirectory() as tmp:
    local = Path(tmp)/"events.csv"
    local.write_bytes(raw)
    events = read_events(local, lower, upper)

# COMMAND ----------
target = f"{catalog}.silver.cdc_state"
spark.sql(f"""CREATE TABLE IF NOT EXISTS {target} (
    kind STRING, symbol STRING, trade_date DATE, event_id BIGINT,
    deleted BOOLEAN, close DECIMAL(18,6), volume BIGINT, batch_hash STRING
) USING DELTA""")
view = f"{catalog}.gold.cdc_current_prices"
spark.sql(f"""CREATE VIEW IF NOT EXISTS {view} AS
SELECT symbol,trade_date,close,volume FROM {target}
WHERE kind='data' AND deleted=false""")
# A checkpoint row for every successful window preserves replay evidence.
state = spark.table(target)
latest = state.where("kind = 'checkpoint'").agg(F.max("event_id")).first()[0] or 0
seen = state.where((F.col("kind")=="checkpoint") & (F.col("event_id")==upper)).select("symbol","batch_hash").collect()
if seen:
    if len(seen)!=1 or seen[0][0]!=str(lower) or seen[0][1]!=digest:
        raise ValueError("Previously committed window changed")
    dbutils.notebook.exit("Already committed")
if latest != lower:
    raise ValueError("Offset gap or out-of-order window")
changes = replay({}, events)
rows = [("data", symbol, day, offset, deleted, price, volume, None)
        for (symbol,day),(offset,deleted,price,volume) in changes.items()]
rows.append(("checkpoint",str(lower),None,upper,False,None,None,digest))
incoming = spark.createDataFrame(rows, schema=state.schema)
# One transaction: data changes, tombstones and checkpoint. No offset advance on failure.
(DeltaTable.forName(spark,target).alias("t")
 .merge(incoming.alias("s"), "t.kind=s.kind AND t.symbol=s.symbol AND t.trade_date <=> s.trade_date")
 .whenMatchedUpdateAll(condition="s.kind='data' AND s.event_id>t.event_id")
 .whenNotMatchedInsertAll()
 .execute())
print({"lower":lower,"upper":upper,"events":len(events),"affected_keys":len(changes)})
