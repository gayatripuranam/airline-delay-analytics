# Power BI Dashboard Guide

Goal: a 4-page report that a manager with no technical background can understand in under a minute per page.

## 1. Load the data
1. Open **Power BI Desktop** > **Get data** > **Text/CSV**.
2. Load each of the 7 files from the export step. In the preview click **Load** (or **Transform Data** to check types first).
3. In **Transform data** (Power Query), check:
   - `pct_*`, `avg_*` columns: **Decimal number**
   - `total_flights`, `*_flights`, `year`, `month`, `dep_hour`: **Whole number**
   - `month_start`, `first_date`, `last_date`: **Date**
4. **Close & Apply**.

## 2. Relationships
Keep it simple. Each gold table is already summarized, so most visuals use one table each. Two optional extras:
- Create a small **Carrier** table: Modeling > **New table**:
  ```DAX
  Carrier = DISTINCT ( SELECTCOLUMNS ( gold_carrier_performance, "carrier_code", gold_carrier_performance[carrier_code], "carrier_name", gold_carrier_performance[carrier_name] ) )
  ```
  Then in **Model view** drag `Carrier[carrier_code]` onto `carrier_code` in `gold_seasonal_trends` and `gold_delay_causes` (one-to-many). One airline slicer then filters both.
- Sort months correctly: select `gold_seasonal_trends[month_name]` > Column tools > **Sort by column** > `month`.

## 3. Measures (Modeling > New measure)
Percentages must be recalculated from counts, never averaged, or the numbers become wrong when filtered.

```DAX
Total Flights = SUM ( gold_seasonal_trends[total_flights] )

Delayed Flights = SUM ( gold_seasonal_trends[delayed_flights] )

On-Time % =
DIVIDE (
    SUM ( gold_seasonal_trends[completed_flights] ) - SUM ( gold_seasonal_trends[delayed_flights] ),
    SUM ( gold_seasonal_trends[completed_flights] )
)

Delay % = DIVIDE ( [Delayed Flights], SUM ( gold_seasonal_trends[completed_flights] ) )

Cancel % = DIVIDE ( SUM ( gold_seasonal_trends[cancelled_flights] ), [Total Flights] )

Avg Arrival Delay (min) =
DIVIDE (
    SUMX ( gold_seasonal_trends, gold_seasonal_trends[avg_arr_delay_min] * gold_seasonal_trends[completed_flights] ),
    SUM ( gold_seasonal_trends[completed_flights] )
)

Delay Minutes = SUM ( gold_delay_causes[delay_minutes] )

Delay Minutes Share =
DIVIDE ( [Delay Minutes], CALCULATE ( [Delay Minutes], ALL ( gold_delay_causes[delay_cause] ) ) )

Time of Day Delay % =
DIVIDE ( SUM ( gold_time_of_day[delayed_flights] ), SUM ( gold_time_of_day[completed_flights] ) )
```
Format the `%` measures as **Percentage** with 1 decimal (Measure tools > Format).

## 4. Pages

### Page 1: Executive Overview
- **Title:** "US Airline On-Time Performance, <months covered>"
- **4 cards:** Total Flights, On-Time %, Avg Arrival Delay (min), Cancel %
- **Line chart:** X = `month_start`, Y = Delay %. Shows the seasonal pattern.
- **Bar chart:** carrier_name by On-Time %, sorted ascending, Top N filter = 5 ("5 least punctual airlines").
- **Slicers:** season, carrier_name.
- **Text box (key finding):** e.g. "1 in 5 flights arrived 15+ minutes late. Summer and December are the worst months."

### Page 2: Airlines
- **Clustered bar:** `gold_carrier_performance` carrier_name by pct_on_time (sorted, data labels on).
- **Table:** carrier_name, total_flights, pct_on_time, pct_cancelled, avg_delay_when_late_min. Add conditional formatting (Background color) on pct_on_time, green to red.
- **Scatter:** X = total_flights, Y = pct_delayed, Details = carrier_name. Do bigger airlines run later?
- **Key finding text box.**

### Page 3: Routes and Airports
- **Table:** top 15 routes by pct_delayed (`gold_route_performance`) with origin_city, dest_city, total_flights, avg_arr_delay_min.
- **Bar chart:** `gold_airport_performance` origin by pct_delayed, Top N 15 by total_flights (busiest airports only).
- **Map (optional):** Location = origin_city, Size = total_flights, Color saturation = pct_delayed. (Maps may need to be enabled under File > Options > Security.)
- **Slicer:** origin_state.

### Page 4: Seasons, Causes and Time of Day
- **Column chart:** season by Delay % (`gold_seasonal_trends`).
- **Stacked column:** X = month_start, Y = Delay Minutes, Legend = delay_cause (`gold_delay_causes`).
- **Donut or 100% bar:** delay_cause by Delay Minutes Share.
- **Column chart:** `gold_time_of_day` time_of_day by Time of Day Delay %. Usually shows delays building up through the day.
- **Key finding text box.**

## 5. Make it friendly for non-technical users
- One question per visual, written as the visual title ("Which airlines are most often late?").
- Use plain names: rename fields in the visual (double-click) from `pct_on_time` to "On-time %".
- One accent color for "bad" (for example red/orange) and grey for everything else.
- Add a small "How to read this" text: "Delayed = arrived 15+ minutes late (US DOT definition)."
- Add a **Data as of** note with the date range.

## 6. Save
- Save as `powerbi/airline_delay_dashboard.pbix`.
- Export page screenshots (or File > Export > PDF) and save PNGs to `docs/images/` for the README.
