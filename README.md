# ✈️ Airline Operations Analytics: Cloud Data Pipeline

**Databricks · PySpark · Delta Lake · Power BI**

A PySpark pipeline on Databricks that processes millions of US domestic flight records from the Bureau of Transportation Statistics and analyzes delays by **route, carrier and season**. The results feed a Power BI dashboard built for non-technical users.

> New to this? Start with **[GUIDE.md](GUIDE.md)**, a step-by-step walkthrough from creating accounts to publishing the dashboard.

## Architecture

```
BTS On-Time CSVs ──► Databricks volume ──► Bronze ──► Silver ──► Gold ──► CSV export ──► Power BI
  (monthly files)     /Volumes/.../raw     raw copy   cleaned    7 summary              4-page
                                           (Delta)    + enriched tables                 dashboard
```

| Layer | Table(s) | What happens |
|---|---|---|
| Bronze | `bronze_flights` | Raw CSVs loaded as-is (all strings) with source file and load time |
| Silver | `silver_flights` | Standardized names, safe type casting, invalid and duplicate rows removed, season / route / time-of-day / delay-bucket / airline-name columns, partitioned by year and month |
| Gold | `gold_kpi_summary`, `gold_carrier_performance`, `gold_route_performance`, `gold_airport_performance`, `gold_seasonal_trends`, `gold_delay_causes`, `gold_time_of_day` | Business-ready aggregates |

## Repository layout

```
airline-delay-analytics/
├── GUIDE.md                       Beginner step-by-step guide
├── notebooks/                     Databricks notebooks (source format, run in order)
│   ├── 00_setup.py                Schema, volumes, unzip, file check
│   ├── 01_bronze_ingest.py        Raw CSV ➜ bronze Delta table
│   ├── 02_silver_clean.py         Cleaning, typing, enrichment
│   ├── 03_gold_aggregates.py      Business aggregates + headline findings
│   └── 04_export_for_powerbi.py   Gold tables ➜ CSV for Power BI
├── sql/analysis_queries.sql       Ad-hoc SQL for the Databricks SQL editor
├── powerbi/DASHBOARD_GUIDE.md     Dashboard pages, layout and DAX measures
├── data/README.md                 Dataset source and column dictionary (data not committed)
└── docs/images/                   Dashboard screenshots
```

## How to run
1. Create a free **Databricks Free Edition** workspace.
2. Download monthly prezipped files from [BTS TranStats](https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ&QO_fu146_anzr=b0-gvzr) and upload them to `/Volumes/workspace/airline/raw/`.
3. Clone this repo into Databricks as a **Git folder**.
4. Run `notebooks/00` to `04` in order on serverless compute.
5. Download the CSVs from `/Volumes/workspace/airline/exports/` and build the report using `powerbi/DASHBOARD_GUIDE.md`.

## Key findings
_Fill these in from the output of `03_gold_aggregates.py`._

- **Flights analysed:** _X million_ (_month year_ to _month year_)
- **On-time rate:** _X%_; average arrival delay _X_ min; _X%_ cancelled
- **Most / least punctual airline:** _name (X%)_ / _name (X%)_
- **Most delayed busy route:** _ORIGIN-DEST (X% delayed)_
- **Worst season:** _season (X% delayed)_
- **Biggest delay cause:** _cause (X% of delay minutes)_
- **Time of day:** delays rise from _X%_ for early-morning flights to _X%_ in the evening

## Dashboard
_Add screenshots to `docs/images/` and link them here, for example:_
`![Executive overview](docs/images/overview.png)`

## Tech
- **Databricks Free Edition** (serverless compute, Unity Catalog volumes, Delta Lake)
- **PySpark** DataFrame API and Spark SQL
- **Power BI Desktop** with DAX measures
- **Git / GitHub** via Databricks Git folders

## Data source
US DOT Bureau of Transportation Statistics, Reporting Carrier On-Time Performance (public domain).
