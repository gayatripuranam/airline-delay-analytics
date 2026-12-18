# Data

Raw data is **not stored in Git** (each month is roughly 250 MB). This folder only documents where it comes from.

## Source
US Bureau of Transportation Statistics (BTS), **Reporting Carrier On-Time Performance (1987-present)**
https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ&QO_fu146_anzr=b0-gvzr

- Tick **Prezipped File**, choose year and month, click **Download**.
- One file per month, about 500k to 600k flights each.
- Public domain US government data.

## Where it goes
Upload to the Databricks volume `/Volumes/workspace/airline/raw/` (see `GUIDE.md` step 3).

## Columns the pipeline uses
The silver notebook accepts either naming style:

| Standard name | Prezipped file | Custom download |
|---|---|---|
| flight_date | FlightDate | FL_DATE |
| carrier_code | Reporting_Airline | OP_UNIQUE_CARRIER |
| flight_number | Flight_Number_Reporting_Airline | OP_CARRIER_FL_NUM |
| origin / dest | Origin / Dest | ORIGIN / DEST |
| origin_city / dest_city | OriginCityName / DestCityName | ORIGIN_CITY_NAME / DEST_CITY_NAME |
| crs_dep_time | CRSDepTime | CRS_DEP_TIME |
| dep_delay / arr_delay | DepDelay / ArrDelay | DEP_DELAY / ARR_DELAY |
| arr_del15 | ArrDel15 | ARR_DEL15 |
| cancelled / diverted | Cancelled / Diverted | CANCELLED / DIVERTED |
| cancellation_code | CancellationCode | CANCELLATION_CODE |
| distance | Distance | DISTANCE |
| delay causes | CarrierDelay, WeatherDelay, NASDelay, SecurityDelay, LateAircraftDelay | CARRIER_DELAY, WEATHER_DELAY, NAS_DELAY, SECURITY_DELAY, LATE_AIRCRAFT_DELAY |

If you use the custom download page, tick at least these fields. If you use a Kaggle copy with other names, add them to `COLUMN_MAP` in `notebooks/02_silver_clean.py`.

## Definitions
- **Delayed:** arrived 15 or more minutes after schedule (US DOT definition).
- **Delay causes** (minutes) are only reported for delayed flights.
- **Cancellation codes:** A = Carrier, B = Weather, C = National Air System, D = Security.
