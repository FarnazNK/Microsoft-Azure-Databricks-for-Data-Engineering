# Databricks notebook source
# MAGIC %md
# MAGIC # Governed snapshot migration lab
# MAGIC Bounded synthetic CSV input; managed Delta tables; publish only after reconciliation.
# MAGIC One authorized writer per catalog. Not an incremental or large-volume ingestion job.

# COMMAND ----------
import csv
import hashlib
import io
import json
import re
from pathlib import Path
from pyspark.sql import functions as F, Window
from pyspark.sql.types import StructType, StructField, StringType

for name, default in [("catalog", "finance_dev"), ("batch_id", ""), ("max_quarantine", "0")]:
    dbutils.widgets.text(name, default)
catalog = dbutils.widgets.get("catalog")
batch = dbutils.widgets.get("batch_id")
max_quarantine = int(dbutils.widgets.get("max_quarantine"))
if catalog not in {"finance_dev", "finance_test", "finance_prod"}:
    raise ValueError("Unknown environment catalog")
if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", batch) or max_quarantine < 0:
    raise ValueError("Invalid batch configuration")

root = Path(f"/Volumes/{catalog}/landing/files/{batch}")
with (root / "manifest.json").open("rb") as stream:
    manifest_bytes = stream.read(65537)
if len(manifest_bytes) > 65536:
    raise ValueError("Oversized manifest")
manifest = json.loads(manifest_bytes)
manifest_hash = hashlib.sha256(manifest_bytes).hexdigest()
headers = {"prices.csv": ["trade_date", "symbol", "close", "volume", "source"],
           "instruments.csv": ["symbol", "sector", "currency"]}
if manifest["version"] != 1 or manifest["batch_id"] != batch or set(manifest["files"]) != set(headers):
    raise ValueError("Manifest contract failed")


def verified_frame(name):
    expected = manifest["files"][name]
    with (root / name).open("rb") as stream:
        raw = stream.read(20 * 1024 * 1024 + 1)
    if len(raw) > 20 * 1024 * 1024 or len(raw) != expected["bytes"] or hashlib.sha256(raw).hexdigest() != expected["sha256"]:
        raise ValueError("File integrity check failed")
    reader = csv.reader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True)
    if next(reader, None) != headers[name]:
        raise ValueError("Unexpected source schema")
    rows = list(reader)
    if not rows or len(rows) != expected["rows"] or any(len(row) != len(headers[name]) for row in rows):
        raise ValueError("Source row reconciliation failed")
    schema = StructType([StructField(x, StringType(), True) for x in headers[name]])
    return spark.createDataFrame(rows, schema)


def table(schema, name):
    return f"{catalog}.{schema}.{name}"


control = table("control", "published_batches")
spark.sql(f"""CREATE TABLE IF NOT EXISTS {control} (
    batch_id STRING, manifest_sha256 STRING, raw_count BIGINT, duplicate_count BIGINT,
    quarantine_count BIGINT, silver_count BIGINT, gold_count BIGINT, published_at TIMESTAMP
) USING DELTA""")
registered = table("control", "registered_batches")
spark.sql(f"""CREATE TABLE IF NOT EXISTS {registered} (
    batch_id STRING, manifest_sha256 STRING, registered_at TIMESTAMP
) USING DELTA""")
# Register before any writes: even a failed batch cannot be reused for changed input.
prior_registration = spark.table(registered).where(F.col("batch_id") == batch).select("manifest_sha256").collect()
if prior_registration and (len(prior_registration) != 1 or prior_registration[0][0] != manifest_hash):
    raise ValueError("Batch ID already registered with different content")
if not prior_registration:
    spark.createDataFrame([(batch, manifest_hash)], "batch_id string, manifest_sha256 string").withColumn(
        "registered_at", F.current_timestamp()).write.format("delta").mode("append").saveAsTable(registered)
previous = spark.table(control).where(F.col("batch_id") == batch).select("manifest_sha256").collect()
if previous:
    if len(previous) != 1 or previous[0][0] != manifest_hash:
        raise ValueError("Published batch ID cannot be reused with a different manifest")
    dbutils.notebook.exit("Already published; no changes")


def write_batch(frame, target):
    tagged = frame.withColumn("batch_id", F.lit(batch))
    if spark.catalog.tableExists(target):
        # Atomic replacement of this unpublished batch only. Never overwrite other batches.
        tagged.write.format("delta").mode("overwrite").option("replaceWhere", f"batch_id = '{batch}'").saveAsTable(target)
    else:
        tagged.write.format("delta").mode("errorifexists").saveAsTable(target)
    return spark.table(target).where(F.col("batch_id") == batch).drop("batch_id")


# COMMAND ----------
raw = verified_frame("prices.csv")
reference = verified_frame("instruments.csv").withColumn("symbol", F.upper(F.trim("symbol")))
if reference.filter(F.col("symbol").isNull() | (F.col("symbol") == "") |
                    (F.trim("sector") == "") | (F.trim("currency") == "")).count():
    raise ValueError("Invalid instrument reference")
if reference.groupBy("symbol").count().filter("count > 1").count():
    raise ValueError("Duplicate reference symbol")

bronze = write_batch(raw.withColumn("source_file", F.lit("prices.csv")), table("bronze", "prices"))
unique = bronze.dropDuplicates(headers["prices.csv"])
typed = (unique.withColumn("date", F.expr("try_cast(trim(trade_date) AS DATE)"))
         .withColumn("ticker", F.upper(F.trim("symbol")))
         .withColumn("price", F.expr("try_cast(trim(close) AS DECIMAL(18,6))"))
         .withColumn("shares", F.expr("try_cast(trim(volume) AS BIGINT)"))
         .join(reference.select(F.col("symbol").alias("ref_symbol"), "sector", "currency"),
               F.col("ticker") == F.col("ref_symbol"), "left"))
classified = typed.withColumn("reason", F.concat_ws(";",
    F.when(F.col("date").isNull(), "invalid_date"),
    F.when(F.col("ref_symbol").isNull(), "unknown_symbol"),
    F.when(F.col("price").isNull() | (F.col("price") <= 0), "invalid_price"),
    F.when(F.col("shares").isNull() | (F.col("shares") < 0), "invalid_volume"),
    F.when(F.col("source").isNull() | (F.trim("source") == ""), "missing_source")))
valid = classified.filter(F.col("reason") == "").withColumn("key_count", F.count("*").over(Window.partitionBy("ticker", "date")))
conflicts = valid.filter("key_count > 1").drop("key_count").withColumn("reason", F.lit("conflicting_observation"))
quarantine = write_batch(classified.filter(F.col("reason") != "").unionByName(conflicts), table("quarantine", "prices"))
silver = write_batch(valid.filter("key_count = 1").select(
    F.col("date").alias("trade_date"), F.col("ticker").alias("symbol"), F.col("price").alias("close"),
    F.col("shares").alias("volume"), "sector", "currency", "source"), table("silver", "prices"))
ordered = Window.partitionBy("symbol").orderBy("trade_date")
trailing = ordered.rowsBetween(-19, 0)
features = (silver.withColumn("previous_close", F.lag("close").over(ordered))
            .withColumn("daily_return", F.col("close").cast("double") / F.col("previous_close").cast("double") - 1.0)
            .withColumn("n_returns", F.count("daily_return").over(trailing))
            .withColumn("annualized_volatility_20d", F.when(F.col("n_returns") == 20,
                F.stddev_samp("daily_return").over(trailing) * F.sqrt(F.lit(252.0)))))
gold_table = table("gold", "price_features")
gold = write_batch(features, gold_table)

# COMMAND ----------
raw_n = bronze.count()
dup_n = raw_n - unique.count()
q_n, s_n, g_n = quarantine.count(), silver.count(), gold.count()
if raw_n != manifest["files"]["prices.csv"]["rows"] or raw_n != dup_n + q_n + s_n or g_n != s_n:
    raise ValueError("Reconciliation failed; batch not published")
if not s_n or q_n > max_quarantine or silver.groupBy("symbol", "trade_date").count().filter("count != 1").count():
    raise ValueError("Quality gate failed; batch not published")
# The consumer sees only the latest quality-gated complete snapshot; base tables remain restricted.
spark.sql(f"""CREATE VIEW IF NOT EXISTS {table('gold', 'published_price_features')} AS
    SELECT g.* FROM {gold_table} g
    JOIN (SELECT batch_id FROM {control} ORDER BY published_at DESC, batch_id DESC LIMIT 1) p
    ON g.batch_id = p.batch_id""")
# Single writer required. A commit to this manifest is the publication boundary.
spark.createDataFrame([(batch, manifest_hash, raw_n, dup_n, q_n, s_n, g_n)],
    "batch_id string, manifest_sha256 string, raw_count long, duplicate_count long, quarantine_count long, silver_count long, gold_count long"
).withColumn("published_at", F.current_timestamp()).write.format("delta").mode("append").saveAsTable(control)
print({"batch_id": batch, "raw": raw_n, "duplicates": dup_n, "quarantine": q_n, "silver": s_n, "gold": g_n})
