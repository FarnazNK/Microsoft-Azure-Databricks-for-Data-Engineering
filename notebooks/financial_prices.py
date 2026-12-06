# Databricks notebook source
# MAGIC %md
# MAGIC # Financial data engineering with PySpark and Delta Lake
# MAGIC Ingest a synthetic price feed, validate records, quarantine failures and compute return features.

# COMMAND ----------
from pyspark.sql import functions as F, Window
from pyspark.sql.types import StructType, StructField, StringType

dbutils.widgets.text("landing_path", "")
dbutils.widgets.text("output_path", "")
landing = dbutils.widgets.get("landing_path").strip().rstrip("/")
output = dbutils.widgets.get("output_path").strip().rstrip("/")
if not landing or not output or landing == output or landing.startswith(output + "/") or output.startswith(landing + "/"):
    raise ValueError("Set separate, non-overlapping landing and output directories.")

def string_schema(names):
    return StructType([StructField(name, StringType(), True) for name in names])

def save_delta(df, name):
    df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(f"{output}/{name}")
    return spark.read.format("delta").load(f"{output}/{name}")

# COMMAND ----------
# Bronze: preserve source values before casting.
fields = ["trade_date", "symbol", "close", "volume", "source"]
raw = spark.read.option("header", True).option("mode", "FAILFAST").schema(string_schema(fields)).csv(f"{landing}/prices.csv")
bronze = save_delta(raw.withColumn("source_file", F.lit("prices.csv")), "bronze_prices")

reference = spark.read.option("header", True).option("mode", "FAILFAST").schema(
    string_schema(["symbol", "sector", "currency"])
).csv(f"{landing}/instruments.csv")
reference = reference.withColumn("symbol", F.upper(F.trim("symbol")))
if reference.filter(F.col("symbol").isNull() | (F.col("symbol") == "")).count():
    raise ValueError("Invalid reference symbol")
if reference.groupBy("symbol").count().filter(F.col("count") > 1).count():
    raise ValueError("Duplicate reference symbol")

# COMMAND ----------
# Silver: remove exact duplicates, retain raw values for quarantine.
unique = bronze.dropDuplicates(fields)
typed = (unique
    .withColumn("date", F.expr("try_cast(trim(trade_date) AS DATE)"))
    .withColumn("ticker", F.upper(F.trim("symbol")))
    .withColumn("price", F.expr("try_cast(trim(close) AS DECIMAL(18, 6))"))
    .withColumn("shares", F.expr("try_cast(trim(volume) AS BIGINT)"))
    .join(reference.select(F.col("symbol").alias("ref_symbol"), "sector", "currency"),
          F.col("ticker") == F.col("ref_symbol"), "left"))

classified = typed.withColumn("reason", F.concat_ws(";",
    F.when(F.col("date").isNull(), "invalid_date"),
    F.when(F.col("ref_symbol").isNull(), "unknown_symbol"),
    F.when(F.col("price").isNull() | (F.col("price") <= 0), "invalid_price"),
    F.when(F.col("shares").isNull() | (F.col("shares") < 0), "invalid_volume"),
    F.when(F.col("source").isNull() | (F.trim("source") == ""), "missing_source")
))
invalid = classified.filter(F.col("reason") != "")
valid = classified.filter(F.col("reason") == "")

# Quarantine all competing valid records rather than select an arbitrary winner.
key_window = Window.partitionBy("ticker", "date")
candidates = valid.withColumn("key_count", F.count("*").over(key_window))
conflicts = (candidates.filter(F.col("key_count") > 1)
             .drop("key_count").withColumn("reason", F.lit("conflicting_observation")))
quarantine = save_delta(invalid.unionByName(conflicts), "quarantine_prices")

silver = save_delta(candidates.filter(F.col("key_count") == 1).select(
    F.col("date").alias("trade_date"), F.col("ticker").alias("symbol"),
    F.col("price").alias("close"), F.col("shares").alias("volume"),
    "sector", "currency", "source"
), "silver_prices")

# COMMAND ----------
# Gold: close-to-close observed returns and 20-observation trailing volatility.
ordered = Window.partitionBy("symbol").orderBy("trade_date")
trailing = ordered.rowsBetween(-19, 0)
features = (silver
    .withColumn("previous_close", F.lag("close").over(ordered))
    .withColumn("daily_return", F.col("close").cast("double") / F.col("previous_close").cast("double") - 1.0)
    .withColumn("n_returns", F.count("daily_return").over(trailing))
    .withColumn("annualized_volatility_20d",
        F.when(F.col("n_returns") == 20, F.stddev_samp("daily_return").over(trailing) * F.sqrt(F.lit(252.0)))))
gold = save_delta(features, "gold_price_features")

# COMMAND ----------
# Reconcile every input row, including duplicates removed and quarantined observations.
raw_count = bronze.count()
duplicate_count = raw_count - unique.count()
silver_count = silver.count()
quarantine_count = quarantine.count()
assert raw_count == duplicate_count + silver_count + quarantine_count
assert gold.count() == silver_count
assert not silver.groupBy("symbol", "trade_date").count().filter(F.col("count") != 1).count()
print({"bronze": raw_count, "duplicates_removed": duplicate_count,
       "quarantined": quarantine_count, "silver": silver_count, "gold": gold.count()})
display(quarantine.groupBy("reason").count())
display(gold.orderBy("symbol", "trade_date"))
