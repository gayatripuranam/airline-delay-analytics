# Databricks notebook source
# MAGIC %md
# MAGIC # 01 · Bronze: ingest the raw CSV files
# MAGIC Reads every CSV in the raw volume **exactly as it is** (all columns as text) and saves it as the Delta table
# MAGIC `workspace.airline.bronze_flights`. Two audit columns are added: which file each row came from, and when it was loaded.
# MAGIC
# MAGIC Why keep everything as text? Bronze is our safety copy. Type fixes happen in silver, so a bad value never stops the load.

# COMMAND ----------

from pyspark.sql import functions as F

CATALOG = "workspace"
SCHEMA = "airline"
RAW_DIR = f"/Volumes/{CATALOG}/{SCHEMA}/raw"
BRONZE_TABLE = f"{CATALOG}.{SCHEMA}.bronze_flights"

# COMMAND ----------

raw = (
    spark.read
    .option("header", True)
    .option("inferSchema", False)   # keep every column as a string in bronze
    .option("quote", '"')
    .option("escape", '"')
    .csv(f"{RAW_DIR}/*.csv")
    # Record which file each row came from (do this straight after the read)
    .withColumn("_source_file", F.col("_metadata.file_name"))
)

# BTS files end every line with a comma, which creates an empty unnamed column (e.g. "_c109"). Drop it.
raw = raw.select([c for c in raw.columns if not (c.startswith("_c") and c[2:].isdigit())])

# Delta does not allow spaces or some symbols in column names
for c in raw.columns:
    clean = c.strip().replace(" ", "_").replace("(", "").replace(")", "")
    if clean != c:
        raw = raw.withColumnRenamed(c, clean)

bronze = raw.withColumn("_ingested_at", F.current_timestamp())

print(f"{len(bronze.columns)} columns")
bronze.printSchema()

# COMMAND ----------

(
    bronze.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", True)
    .saveAsTable(BRONZE_TABLE)
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Check the load

# COMMAND ----------

counts = spark.table(BRONZE_TABLE).groupBy("_source_file").count().orderBy("_source_file")
display(counts)
total = spark.table(BRONZE_TABLE).count()
print(f"Bronze rows: {total:,}")
