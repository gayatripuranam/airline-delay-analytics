# Databricks notebook source
# MAGIC %md
# MAGIC # 00 · Setup
# MAGIC Creates the schema and volumes for the project, unzips any uploaded zip files, and lists the raw files.
# MAGIC
# MAGIC **Before running:** upload your BTS CSV (or zip) files to the volume `workspace.airline.raw`
# MAGIC (Catalog > workspace > airline > raw > *Upload to this volume*). See `GUIDE.md`, step 3.
# MAGIC
# MAGIC **Compute:** Serverless.

# COMMAND ----------

# Project settings. Every notebook uses these same names.
CATALOG = "workspace"   # Free Edition's default catalog
SCHEMA = "airline"      # our own schema (a folder for tables)

RAW_DIR = f"/Volumes/{CATALOG}/{SCHEMA}/raw"
EXPORT_DIR = f"/Volumes/{CATALOG}/{SCHEMA}/exports"

# COMMAND ----------

# Create the schema and the two volumes if they do not exist yet.
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.{SCHEMA}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {CATALOG}.{SCHEMA}.raw")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {CATALOG}.{SCHEMA}.exports")
print("Schema and volumes are ready.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Unzip any uploaded zip files
# MAGIC If you uploaded the BTS `.zip` files instead of the CSVs, this cell extracts the CSV inside each one.

# COMMAND ----------

import os
import zipfile

for name in sorted(os.listdir(RAW_DIR)):
    if not name.lower().endswith(".zip"):
        continue
    zip_path = os.path.join(RAW_DIR, name)
    with zipfile.ZipFile(zip_path) as zf:
        for member in zf.namelist():
            if member.lower().endswith(".csv"):
                # Name the CSV after the zip so each month stays distinct
                target = os.path.join(RAW_DIR, name[:-4] + ".csv")
                if os.path.exists(target):
                    print(f"Already extracted: {target}")
                    continue
                with zf.open(member) as src, open(target, "wb") as dst:
                    while chunk := src.read(16 * 1024 * 1024):
                        dst.write(chunk)
                print(f"Extracted {member} -> {target}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Check the raw files

# COMMAND ----------

files = [f for f in dbutils.fs.ls(RAW_DIR) if f.name.lower().endswith(".csv")]
total_mb = sum(f.size for f in files) / 1024 / 1024
for f in files:
    print(f"{f.name:45s} {f.size / 1024 / 1024:8.1f} MB")
print(f"\n{len(files)} CSV files, {total_mb:,.0f} MB in total")
assert files, f"No CSV files found in {RAW_DIR}. Upload your data first (GUIDE.md step 3)."

# COMMAND ----------

# Peek at the first lines of one file to see its column names
first = files[0].path.replace("dbfs:", "")
print(dbutils.fs.head(first, 1500))
