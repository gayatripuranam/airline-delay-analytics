-- Ad-hoc analysis queries. Run in Databricks: SQL Editor (left menu), choose your serverless warehouse.
-- All tables live in workspace.airline.

-- 1. Top 10 most delayed busy routes
SELECT route, origin_city, dest_city, total_flights, pct_delayed, avg_arr_delay_min
FROM workspace.airline.gold_route_performance
ORDER BY pct_delayed DESC
LIMIT 10;

-- 2. Airline league table
SELECT on_time_rank, carrier_name, total_flights, pct_on_time, pct_cancelled, avg_delay_when_late_min
FROM workspace.airline.gold_carrier_performance
ORDER BY on_time_rank;

-- 3. Delay rate by season (weighted across airlines)
SELECT season,
       SUM(total_flights) AS flights,
       ROUND(SUM(delayed_flights) / SUM(completed_flights) * 100, 1) AS pct_delayed
FROM workspace.airline.gold_seasonal_trends
GROUP BY season
ORDER BY pct_delayed DESC;

-- 4. Share of delay minutes by cause
SELECT delay_cause,
       SUM(delay_minutes) AS minutes,
       ROUND(SUM(delay_minutes) * 100 / SUM(SUM(delay_minutes)) OVER (), 1) AS pct_of_minutes
FROM workspace.airline.gold_delay_causes
GROUP BY delay_cause
ORDER BY minutes DESC;

-- 5. Delay rate by scheduled departure hour
SELECT dep_hour,
       ROUND(SUM(delayed_flights) / SUM(completed_flights) * 100, 1) AS pct_delayed
FROM workspace.airline.gold_time_of_day
GROUP BY dep_hour
ORDER BY dep_hour;

-- 6. Worst day of the week
SELECT day_of_week,
       ROUND(SUM(delayed_flights) / SUM(completed_flights) * 100, 1) AS pct_delayed
FROM workspace.airline.gold_time_of_day
GROUP BY day_of_week, day_of_week_num
ORDER BY day_of_week_num;

-- 7. Straight from silver: worst single days (weather events show up here)
SELECT flight_date, COUNT(*) AS flights,
       ROUND(AVG(is_delayed) * 100, 1) AS pct_delayed,
       ROUND(AVG(cancelled) * 100, 1) AS pct_cancelled
FROM workspace.airline.silver_flights
GROUP BY flight_date
ORDER BY pct_cancelled DESC
LIMIT 10;
