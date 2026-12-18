# Databricks notebook source
# MAGIC %md
# MAGIC # 04 · Export gold tables for Power BI
# MAGIC Writes each gold table to **one CSV file** in the volume `workspace.airline.exports`.
# MAGIC Then download them: Catalog > workspace > airline > exports > (file) > ⋮ > **Download**.
# MAGIC
# MAGIC Gold tables are small (thousands of rows, not millions), so converting them to pandas is safe and gives a single clean file.

# COMMAND ----------

CATALOG = "workspace"
SCHEMA = "airline"
EXPORT_DIR = f"/Volumes/{CATALOG}/{SCHEMA}/exports"

spark.sql(f"CREATE VOLUME IF NOT EXISTS {CATALOG}.{SCHEMA}.exports")

GOLD_TABLES = [
    "gold_kpi_summary",
    "gold_carrier_performance",
    "gold_route_performance",
    "gold_airport_performance",
    "gold_seasonal_trends",
    "gold_delay_causes",
    "gold_time_of_day",
]

# COMMAND ----------

for name in GOLD_TABLES:
    pdf = spark.table(f"{CATALOG}.{SCHEMA}.{name}").toPandas()
    path = f"{EXPORT_DIR}/{name}.csv"
    pdf.to_csv(path, index=False)
    print(f"{name:28s} {len(pdf):>8,} rows -> {path}")

# COMMAND ----------

display(dbutils.fs.ls(EXPORT_DIR))
