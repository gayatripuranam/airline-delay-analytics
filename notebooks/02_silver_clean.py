# Databricks notebook source
# MAGIC %md
# MAGIC # 02 · Silver: clean and enrich
# MAGIC Turns the raw bronze table into a clean, typed table `workspace.airline.silver_flights`:
# MAGIC 1. **Standard column names.** Works with both BTS formats (prezipped `FlightDate` style and custom-download `FL_DATE` style).
# MAGIC 2. **Correct types.** Dates as dates, delays as numbers. Bad values become empty (null) instead of crashing.
# MAGIC 3. **Remove bad rows.** No date, airline or airport means the row cannot be analysed.
# MAGIC 4. **Helper columns.** Season, route, departure hour, time of day, delay bucket, airline name.

# COMMAND ----------

from pyspark.sql import functions as F

CATALOG = "workspace"
SCHEMA = "airline"
BRONZE_TABLE = f"{CATALOG}.{SCHEMA}.bronze_flights"
SILVER_TABLE = f"{CATALOG}.{SCHEMA}.silver_flights"

bronze = spark.table(BRONZE_TABLE)
print(f"Bronze rows: {bronze.count():,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Map source columns to standard names
# MAGIC For each standard name we list the possible source names. Matching ignores upper/lower case and underscores,
# MAGIC so `FlightDate`, `FL_DATE` and `fl_date` all match. If your file uses another name, add it to the list.

# COMMAND ----------

COLUMN_MAP = {
    # standard name:        possible source names
    "flight_date":          ["FlightDate", "FL_DATE"],
    "carrier_code":         ["Reporting_Airline", "OP_UNIQUE_CARRIER", "OP_CARRIER", "IATA_CODE_Reporting_Airline", "AIRLINE_CODE"],
    "flight_number":        ["Flight_Number_Reporting_Airline", "OP_CARRIER_FL_NUM", "FL_NUMBER"],
    "origin":               ["Origin", "ORIGIN"],
    "origin_city":          ["OriginCityName", "ORIGIN_CITY_NAME", "ORIGIN_CITY"],
    "origin_state":         ["OriginState", "ORIGIN_STATE_ABR"],
    "dest":                 ["Dest", "DEST"],
    "dest_city":            ["DestCityName", "DEST_CITY_NAME", "DEST_CITY"],
    "dest_state":           ["DestState", "DEST_STATE_ABR"],
    "crs_dep_time":         ["CRSDepTime", "CRS_DEP_TIME"],
    "dep_delay":            ["DepDelay", "DEP_DELAY"],
    "crs_arr_time":         ["CRSArrTime", "CRS_ARR_TIME"],
    "arr_delay":            ["ArrDelay", "ARR_DELAY"],
    "arr_del15":            ["ArrDel15", "ARR_DEL15"],
    "cancelled":            ["Cancelled", "CANCELLED"],
    "cancellation_code":    ["CancellationCode", "CANCELLATION_CODE"],
    "diverted":             ["Diverted", "DIVERTED"],
    "distance":             ["Distance", "DISTANCE"],
    "carrier_delay":        ["CarrierDelay", "CARRIER_DELAY", "DELAY_DUE_CARRIER"],
    "weather_delay":        ["WeatherDelay", "WEATHER_DELAY", "DELAY_DUE_WEATHER"],
    "nas_delay":            ["NASDelay", "NAS_DELAY", "DELAY_DUE_NAS"],
    "security_delay":       ["SecurityDelay", "SECURITY_DELAY", "DELAY_DUE_SECURITY"],
    "late_aircraft_delay":  ["LateAircraftDelay", "LATE_AIRCRAFT_DELAY", "DELAY_DUE_LATE_AIRCRAFT"],
}

REQUIRED = ["flight_date", "carrier_code", "origin", "dest", "arr_delay", "cancelled"]


def norm(name):
    return name.lower().replace("_", "")


available = {norm(c): c for c in bronze.columns}
selected, missing = [], []
for std, candidates in COLUMN_MAP.items():
    src = next((available[norm(c)] for c in candidates if norm(c) in available), None)
    if src is None:
        missing.append(std)
        selected.append(F.lit(None).cast("string").alias(std))
    else:
        selected.append(F.col(f"`{src}`").alias(std))

print("Not found in your files (filled with nulls):", missing or "none")
bad = [c for c in REQUIRED if c in missing]
assert not bad, f"Required columns missing: {bad}. Add your file's column names to COLUMN_MAP."

df = bronze.select(*selected, "_source_file")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Fix data types
# MAGIC `try_cast` and `try_to_timestamp` return null for bad values instead of failing.

# COMMAND ----------

def to_num(col, typ="double"):
    return F.expr(f"try_cast(trim({col}) AS {typ})")


df = df.withColumn(
    "flight_date",
    F.coalesce(
        F.expr("to_date(try_to_timestamp(trim(flight_date), 'yyyy-MM-dd'))"),
        F.expr("to_date(try_to_timestamp(trim(flight_date), 'M/d/yyyy h:mm:ss a'))"),
        F.expr("to_date(try_to_timestamp(trim(flight_date), 'M/d/yyyy'))"),
    ),
)

for c in ["dep_delay", "arr_delay", "distance", "carrier_delay", "weather_delay",
          "nas_delay", "security_delay", "late_aircraft_delay", "arr_del15",
          "cancelled", "diverted"]:
    df = df.withColumn(c, to_num(c))

for c in ["crs_dep_time", "crs_arr_time"]:
    df = df.withColumn(c, to_num(c, "int"))

df = (
    df
    .withColumn("cancelled", F.coalesce(F.col("cancelled"), F.lit(0.0)).cast("int"))
    .withColumn("diverted", F.coalesce(F.col("diverted"), F.lit(0.0)).cast("int"))
    .withColumn("arr_del15", F.col("arr_del15").cast("int"))
    .withColumn("flight_number", F.trim("flight_number"))
    .withColumn("carrier_code", F.upper(F.trim("carrier_code")))
    .withColumn("origin", F.upper(F.trim("origin")))
    .withColumn("dest", F.upper(F.trim("dest")))
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Remove rows we cannot analyse

# COMMAND ----------

before = df.count()
df = df.filter(
    F.col("flight_date").isNotNull()
    & F.col("carrier_code").isNotNull() & (F.col("carrier_code") != "")
    & F.col("origin").isNotNull() & F.col("dest").isNotNull()
)
# The same flight (date + airline + flight number + route) should appear once
df = df.dropDuplicates(["flight_date", "carrier_code", "flight_number", "origin", "dest", "crs_dep_time"])
after = df.count()
print(f"Removed {before - after:,} bad or duplicate rows ({(before - after) / max(before, 1):.2%})")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Add helper columns

# COMMAND ----------

# Airline names (codes used by BTS). Unknown codes keep the code as the name.
CARRIER_NAMES = {
    "AA": "American Airlines", "AS": "Alaska Airlines", "B6": "JetBlue Airways",
    "DL": "Delta Air Lines", "F9": "Frontier Airlines", "G4": "Allegiant Air",
    "HA": "Hawaiian Airlines", "MQ": "Envoy Air", "NK": "Spirit Airlines",
    "OH": "PSA Airlines", "OO": "SkyWest Airlines", "UA": "United Airlines",
    "WN": "Southwest Airlines", "YX": "Republic Airways", "9E": "Endeavor Air",
    "YV": "Mesa Airlines", "QX": "Horizon Air", "ZW": "Air Wisconsin",
    "EV": "ExpressJet", "C5": "CommuteAir", "G7": "GoJet Airlines",
}
carriers = spark.createDataFrame(list(CARRIER_NAMES.items()), ["carrier_code", "carrier_name_lookup"])

month = F.month("flight_date")
dep_hour = (F.col("crs_dep_time") / 100).cast("int") % 24

silver = (
    df.join(F.broadcast(carriers), "carrier_code", "left")
    .withColumn("carrier_name", F.coalesce("carrier_name_lookup", "carrier_code"))
    .drop("carrier_name_lookup")
    # calendar
    .withColumn("year", F.year("flight_date"))
    .withColumn("month", month)
    .withColumn("month_name", F.date_format("flight_date", "MMM"))
    .withColumn("quarter", F.quarter("flight_date"))
    .withColumn("day_of_week", F.date_format("flight_date", "EEE"))
    .withColumn("day_of_week_num", F.dayofweek("flight_date"))  # 1 = Sunday
    .withColumn(
        "season",
        F.when(month.isin(12, 1, 2), "Winter")
        .when(month.isin(3, 4, 5), "Spring")
        .when(month.isin(6, 7, 8), "Summer")
        .otherwise("Fall"),
    )
    .withColumn("is_holiday_peak", month.isin(7, 12).cast("int"))  # summer + December travel peaks
    # route and time of day
    .withColumn("route", F.concat_ws("-", "origin", "dest"))
    .withColumn("dep_hour", dep_hour)
    .withColumn(
        "time_of_day",
        F.when(dep_hour < 6, "1 Red-eye (0-5)")
        .when(dep_hour < 12, "2 Morning (6-11)")
        .when(dep_hour < 17, "3 Afternoon (12-16)")
        .when(dep_hour < 21, "4 Evening (17-20)")
        .otherwise("5 Night (21-23)"),
    )
    # delay flags (US DOT rule: delayed = arrived 15+ minutes late)
    .withColumn("completed", ((F.col("cancelled") == 0) & (F.col("diverted") == 0)).cast("int"))
    .withColumn(
        "is_delayed",
        F.when(F.col("completed") == 1, F.coalesce("arr_del15", (F.col("arr_delay") >= 15).cast("int"))),
    )
    .withColumn(
        "delay_bucket",
        F.when(F.col("cancelled") == 1, "Cancelled")
        .when(F.col("diverted") == 1, "Diverted")
        .when(F.col("arr_delay") < 0, "Early")
        .when(F.col("arr_delay") < 15, "On time (<15 min)")
        .when(F.col("arr_delay") < 60, "15-59 min late")
        .when(F.col("arr_delay") < 180, "1-3 hours late")
        .otherwise("3+ hours late"),
    )
    .withColumn(
        "cancellation_reason",
        F.when(F.col("cancellation_code") == "A", "Carrier")
        .when(F.col("cancellation_code") == "B", "Weather")
        .when(F.col("cancellation_code") == "C", "National Air System")
        .when(F.col("cancellation_code") == "D", "Security"),
    )
)

# COMMAND ----------

(
    silver.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", True)
    .partitionBy("year", "month")
    .saveAsTable(SILVER_TABLE)
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Quality checks

# COMMAND ----------

s = spark.table(SILVER_TABLE)
display(
    s.agg(
        F.count("*").alias("rows"),
        F.min("flight_date").alias("first_date"),
        F.max("flight_date").alias("last_date"),
        F.countDistinct("carrier_code").alias("airlines"),
        F.countDistinct("origin").alias("airports"),
        F.round(F.avg("is_delayed") * 100, 1).alias("pct_delayed"),
        F.round(F.avg("cancelled") * 100, 2).alias("pct_cancelled"),
        F.sum(F.col("crs_dep_time").isNull().cast("int")).alias("missing_dep_time"),
    )
)
display(s.limit(10))
