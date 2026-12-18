# Databricks notebook source
# MAGIC %md
# MAGIC # 03 · Gold: business summary tables
# MAGIC Builds the small, ready-to-use tables that answer the project's questions and feed the Power BI dashboard.
# MAGIC
# MAGIC | Table | Question |
# MAGIC |---|---|
# MAGIC | `gold_kpi_summary` | Overall flights, on-time %, average delay, cancellation % |
# MAGIC | `gold_carrier_performance` | Which airlines are most / least punctual? |
# MAGIC | `gold_route_performance` | Which routes have the worst delays? |
# MAGIC | `gold_airport_performance` | Which departure airports cause the most delays? |
# MAGIC | `gold_seasonal_trends` | How do delays change by month and season (per airline)? |
# MAGIC | `gold_delay_causes` | What causes delay minutes, by month and airline? |
# MAGIC | `gold_time_of_day` | Do early flights really run more on time? |

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

CATALOG = "workspace"
SCHEMA = "airline"
SILVER_TABLE = f"{CATALOG}.{SCHEMA}.silver_flights"
MIN_ROUTE_FLIGHTS = 300   # ignore tiny routes, their percentages are not reliable

silver = spark.table(SILVER_TABLE)


def save(df, name):
    full = f"{CATALOG}.{SCHEMA}.{name}"
    df.write.format("delta").mode("overwrite").option("overwriteSchema", True).saveAsTable(full)
    print(f"Saved {full}: {spark.table(full).count():,} rows")


def performance_metrics():
    """Standard metrics used in every gold table."""
    return [
        F.count("*").alias("total_flights"),
        F.sum("completed").alias("completed_flights"),
        F.sum("cancelled").alias("cancelled_flights"),
        F.sum("diverted").alias("diverted_flights"),
        F.sum("is_delayed").alias("delayed_flights"),
        F.round(F.avg("is_delayed") * 100, 2).alias("pct_delayed"),
        F.round((1 - F.avg("is_delayed")) * 100, 2).alias("pct_on_time"),
        F.round(F.avg("cancelled") * 100, 2).alias("pct_cancelled"),
        F.round(F.avg(F.when(F.col("completed") == 1, F.col("arr_delay"))), 2).alias("avg_arr_delay_min"),
        F.round(F.avg(F.when(F.col("is_delayed") == 1, F.col("arr_delay"))), 2).alias("avg_delay_when_late_min"),
        F.round(F.avg(F.when(F.col("completed") == 1, F.col("dep_delay"))), 2).alias("avg_dep_delay_min"),
    ]

# COMMAND ----------

# 1. Overall KPIs
save(
    silver.agg(
        *performance_metrics(),
        F.min("flight_date").alias("first_date"),
        F.max("flight_date").alias("last_date"),
        F.countDistinct("carrier_code").alias("airlines"),
        F.countDistinct("origin").alias("airports"),
        F.countDistinct("route").alias("routes"),
    ),
    "gold_kpi_summary",
)

# COMMAND ----------

# 2. Airline (carrier) performance
save(
    silver.groupBy("carrier_code", "carrier_name")
    .agg(*performance_metrics(), F.round(F.avg("distance"), 0).alias("avg_distance_miles"))
    .withColumn("on_time_rank", F.dense_rank().over(Window.orderBy(F.desc("pct_on_time"))))
    .orderBy("on_time_rank"),
    "gold_carrier_performance",
)

# COMMAND ----------

# 3. Route performance (origin -> destination), busy routes only
save(
    silver.groupBy("route", "origin", "origin_city", "dest", "dest_city")
    .agg(*performance_metrics(), F.round(F.avg("distance"), 0).alias("distance_miles"),
         F.countDistinct("carrier_code").alias("airlines_on_route"))
    .filter(F.col("total_flights") >= MIN_ROUTE_FLIGHTS)
    .orderBy(F.desc("pct_delayed")),
    "gold_route_performance",
)

# COMMAND ----------

# 4. Departure airport performance
save(
    silver.groupBy("origin", "origin_city", "origin_state")
    .agg(*performance_metrics())
    .filter(F.col("total_flights") >= MIN_ROUTE_FLIGHTS)
    .orderBy(F.desc("total_flights")),
    "gold_airport_performance",
)

# COMMAND ----------

# 5. Seasonal trends: by year, month, season and airline
#    (Power BI can sum/average across airlines, or filter to one)
save(
    silver.groupBy("year", "month", "month_name", "quarter", "season", "carrier_code", "carrier_name")
    .agg(*performance_metrics())
    .withColumn("month_start", F.make_date("year", "month", F.lit(1)))
    .orderBy("year", "month", "carrier_code"),
    "gold_seasonal_trends",
)

# COMMAND ----------

# 6. Delay causes (minutes). BTS only fills these for flights 15+ minutes late.
causes = {
    "Carrier": "carrier_delay",
    "Weather": "weather_delay",
    "National Air System": "nas_delay",
    "Security": "security_delay",
    "Late-arriving aircraft": "late_aircraft_delay",
}
by = ["year", "month", "season", "carrier_code", "carrier_name"]
long_causes = None
for label, col in causes.items():
    part = (
        silver.filter(F.col("is_delayed") == 1)
        .groupBy(*by)
        .agg(F.sum(F.coalesce(F.col(col), F.lit(0.0))).alias("delay_minutes"),
             F.sum((F.col(col) > 0).cast("int")).alias("flights_affected"))
        .withColumn("delay_cause", F.lit(label))
    )
    long_causes = part if long_causes is None else long_causes.unionByName(part)

save(long_causes.withColumn("month_start", F.make_date("year", "month", F.lit(1))), "gold_delay_causes")

# COMMAND ----------

# 7. Time of day and day of week
save(
    silver.groupBy("time_of_day", "dep_hour", "day_of_week", "day_of_week_num", "season")
    .agg(*performance_metrics())
    .orderBy("dep_hour", "day_of_week_num"),
    "gold_time_of_day",
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Headline findings
# MAGIC Copy these numbers into the **Key findings** section of `README.md`.

# COMMAND ----------

g = lambda n: spark.table(f"{CATALOG}.{SCHEMA}.{n}")

k = g("gold_kpi_summary").first()
print(f"Flights analysed: {k.total_flights:,} ({k.first_date} to {k.last_date})")
print(f"On time: {k.pct_on_time}%   Cancelled: {k.pct_cancelled}%   Avg arrival delay: {k.avg_arr_delay_min} min")

carriers = g("gold_carrier_performance").orderBy(F.desc("pct_on_time")).collect()
print(f"Most punctual airline:  {carriers[0].carrier_name} ({carriers[0].pct_on_time}% on time)")
print(f"Least punctual airline: {carriers[-1].carrier_name} ({carriers[-1].pct_on_time}% on time)")

r = g("gold_route_performance").orderBy(F.desc("pct_delayed")).first()
print(f"Most delayed busy route: {r.route} ({r.pct_delayed}% delayed over {r.total_flights:,} flights)")

s = g("gold_seasonal_trends").groupBy("season").agg(
    (F.sum("delayed_flights") / F.sum("completed_flights") * 100).alias("pct")).orderBy(F.desc("pct")).first()
print(f"Worst season: {s.season} ({s.pct:.1f}% delayed)")

c = g("gold_delay_causes").groupBy("delay_cause").agg(F.sum("delay_minutes").alias("m"))
tot = c.agg(F.sum("m")).first()[0]
top = c.orderBy(F.desc("m")).first()
print(f"Biggest delay cause: {top.delay_cause} ({top.m / tot:.0%} of delay minutes)")

t = g("gold_time_of_day").groupBy("time_of_day").agg(
    (F.sum("delayed_flights") / F.sum("completed_flights") * 100).alias("pct")).orderBy("time_of_day").collect()
for row in t:
    print(f"  {row.time_of_day:22s} {row.pct:5.1f}% delayed")
