# Beginner's Guide: Airline Delay Analytics from Zero

This guide walks you through the whole project, one step at a time. You do not need any prior setup. Plan for about 4 to 6 sessions of 1 to 2 hours each.

**What you will build**

1. A **PySpark pipeline on Databricks** that loads millions of US flight records, cleans them, and builds summary tables (delays by route, carrier, and season).
2. A **Power BI dashboard** that turns those tables into charts a non-technical manager can read.
3. A **GitHub repository** that stores all your code, so you can find it again and show it to recruiters.

**How the pieces fit together**

```
BTS website (raw CSV files)
        |
        v   upload
Databricks volume  -->  Bronze table  -->  Silver table  -->  Gold tables
                        (raw copy)        (clean)            (summaries)
                                                                  |
                                                                  v  export CSV
                                                           Power BI dashboard
All code lives in GitHub  <-- synced from Databricks Git folder
```

---

## Step 0: Words you will see

| Word | Plain meaning |
|---|---|
| **Databricks** | A website where you write and run data code on cloud computers. |
| **Spark / PySpark** | A tool for processing data too big for Excel. PySpark is Spark written in Python. |
| **Notebook** | A page of code split into cells. You run one cell at a time and see the result below it. |
| **DataFrame** | A table of data inside Spark (rows and columns, like a spreadsheet). |
| **Delta table** | A table saved permanently in Databricks. |
| **Volume** | A folder in Databricks where you upload raw files. |
| **Bronze / Silver / Gold** | The three stages of the pipeline: raw, cleaned, summarized. This is called the "medallion architecture". |
| **Git** | A tool that saves versions of your code. |
| **GitHub** | A website that stores Git projects online. |
| **Repository (repo)** | One project folder tracked by Git. |
| **Commit** | A saved snapshot of your code with a short message. |
| **Push / Pull** | Upload your commits to GitHub / download others' commits from GitHub. |

---

## Step 1: Create your accounts (about 30 minutes)

### 1a. GitHub (free)
1. Go to https://github.com/signup
2. Choose a **professional username**, because recruiters will see it (for example `gayatri-data` or `gayatri-analytics`). Avoid nicknames.
3. Verify your email.
4. Optional but nice: add a profile photo and a one-line bio such as "Data analyst | PySpark | Power BI".

### 1b. Databricks Free Edition (free)
Databricks Community Edition was retired in 2025. Its replacement is **Free Edition**.
1. Go to https://www.databricks.com/learn/free-edition and click **Sign up**.
2. Sign up with your email or Google account.
3. When it finishes, you land in your **workspace**. Bookmark the URL.

What Free Edition gives you: serverless compute (no cluster to set up), notebooks, a SQL editor, and Unity Catalog storage. Limits: small compute, a daily usage quota, and no paid support. That is plenty for this project.

### 1c. Power BI Desktop (free)
- **Windows:** install "Power BI Desktop" from the Microsoft Store (search for it) or from https://www.microsoft.com/power-platform/products/power-bi/desktop
- **Mac:** Power BI Desktop does not run on Mac. Options: use a Windows PC or laptop, run Windows in a virtual machine (Parallels), or use a cloud Windows PC. Tell me if you are on a Mac and we can pick one.
- You do **not** need to sign in to build reports in Power BI Desktop. Publishing to the web needs a work or school email, which is optional for this project.

### 1d. Git on your computer (optional for now)
You can do everything through the Databricks and GitHub websites. If you later want Git on your own laptop:
- Windows: https://git-scm.com/download/win
- Mac: open Terminal and type `git --version`; it offers to install it.

---

## Step 2: Download the dataset (about 20 minutes)

We use the official **US Bureau of Transportation Statistics (BTS) "Reporting Carrier On-Time Performance"** data. Every US domestic flight from major airlines, about 500,000 to 600,000 flights per month. Twelve months is over 6 million rows, which makes this a real "big data" project.

1. Go to: https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ&QO_fu146_anzr=b0-gvzr
2. Tick **"Prezipped File"** at the top.
3. Choose a **Year** (for example 2025) and a **Month** (start with January).
4. Click **Download**. You get a zip file of about 25 to 40 MB.
5. Unzip it. Inside is one CSV of about 200 to 300 MB.
6. Repeat for more months. Start with **3 months** while learning, then add the rest of the year for the final version.

Tip: rename each CSV so it is easy to recognize, for example `ontime_2025_01.csv`, `ontime_2025_02.csv`.

**Alternative:** Kaggle has ready-made copies (search Kaggle for "airline delay and cancellation data"). The code in this project handles both the BTS prezipped format and the BTS custom-download format. If you use a Kaggle copy, check the column names against `data/README.md`.

**Do not put the CSV files in Git.** They are too big. The `.gitignore` file already blocks them.

---

## Step 3: Set up Databricks storage (about 15 minutes)

1. In Databricks, click **Catalog** in the left menu.
2. Open catalog **workspace**. You will create your own schema (a folder for tables):
   - Click **Create schema**, name it `airline`, click **Create**.
3. Open the new `airline` schema, click **Create** > **Volume**, name it `raw`, type **Managed**, click **Create**.
4. Open the `raw` volume, click **Upload to this volume**, and upload your CSV files.

Your files now live at a path like:
```
/Volumes/workspace/airline/raw/ontime_2025_01.csv
```

If an upload is too large or slow, upload the zip files instead and the setup notebook will unzip them for you (see `notebooks/00_setup.py`).

---

## Step 4: Put the project code in Databricks with Git (about 20 minutes)

The cleanest way is to create the GitHub repo first and let Databricks pull it in. That way every change you make in Databricks can be committed straight to GitHub.

### 4a. Create the GitHub repository
1. On GitHub, click **+** (top right) > **New repository**.
2. Name: `airline-delay-analytics`. Description: "PySpark on Databricks + Power BI: US airline delay analysis".
3. Choose **Public** (so recruiters can see it). Do not tick "Add a README" (we already have one).
4. Click **Create repository**.
5. On the next page, click **"uploading an existing file"**, drag in all the files from this starter kit (keep the folders), and click **Commit changes**.
   - Tip: GitHub's web upload keeps folders if you drag the folders themselves in. Or ask me and I can push it for you once you give the go-ahead.

### 4b. Connect GitHub to Databricks
1. On GitHub: click your photo > **Settings** > **Developer settings** > **Personal access tokens** > **Fine-grained tokens** > **Generate new token**.
   - Name it `databricks`, set an expiry (for example 90 days).
   - Repository access: **Only select repositories** > `airline-delay-analytics`.
   - Permissions: **Contents: Read and write**.
   - Click **Generate** and copy the token. Treat it like a password and never paste it into code.
2. In Databricks: click your initials (top right) > **Settings** > **Linked accounts** > **Add Git credential**.
   - Provider: GitHub. Paste your GitHub username and the token. Save.
3. In Databricks: **Workspace** (left menu) > your user folder > **Create** > **Git folder**.
   - Paste your repo URL, for example `https://github.com/<your-username>/airline-delay-analytics`
   - Click **Create Git folder**. The notebooks appear.

---

## Step 5: Run the pipeline (about 1 to 2 hours, mostly waiting)

Open each notebook in the `notebooks` folder in order. At the top right, make sure compute is set to **Serverless**. Click **Run all**, or run cell by cell to learn what each one does (recommended).

| Notebook | What it does | Output |
|---|---|---|
| `00_setup.py` | Creates the schema and volume if missing, lists your files, unzips any zips. | Confirms your data is in place |
| `01_bronze_ingest.py` | Reads every CSV as-is and saves it as a table. Adds the source file name and load time. | `airline.bronze_flights` |
| `02_silver_clean.py` | Renames columns, fixes data types, removes bad rows, adds helper columns (season, route, time-of-day, delay buckets). | `airline.silver_flights` |
| `03_gold_aggregates.py` | Builds the summary tables used by the dashboard. | 7 `airline.gold_*` tables |
| `04_export_for_powerbi.py` | Writes each gold table to a single CSV file you can download. | 7 CSVs in `/Volumes/workspace/airline/exports/` |

**Bronze, silver and gold, in plain words**
- **Bronze** keeps the raw data exactly as it came. If you ever make a mistake later, you can rebuild from here.
- **Silver** is the clean, trustworthy version: correct types, no junk rows, friendly column names.
- **Gold** is the business answers: small summary tables that a dashboard can load instantly.

**Checks to do after each notebook**
- Row counts: bronze should equal the total rows of your CSVs. Silver is slightly fewer (bad rows removed). The notebook prints both.
- Open **Catalog** > `workspace` > `airline` and click a table, then **Sample data**, to see it.

---

## Step 6: The analyses (what the gold tables answer)

| Gold table | Business question |
|---|---|
| `gold_kpi_summary` | Overall: how many flights, % on time, average delay, % cancelled? |
| `gold_carrier_performance` | Which airlines are most and least punctual? |
| `gold_route_performance` | Which routes (origin to destination) have the worst delays? (only routes with enough flights) |
| `gold_airport_performance` | Which departure airports cause the most delays? |
| `gold_seasonal_trends` | How do delays change by month and season? |
| `gold_delay_causes` | What causes delays: the airline, weather, air traffic system, security, or a late incoming plane? |
| `gold_time_of_day` | Are early morning flights really more on time than evening ones? |

The definition used everywhere: a flight is **delayed** if it arrives **15 minutes or more** late. That is the official US DOT definition, and the BTS column `ArrDel15` already marks it.

You can also explore with SQL: open **SQL Editor** in Databricks and paste queries from `sql/analysis_queries.sql`.

---

## Step 7: Get the data into Power BI (about 20 minutes)

**Option A (simplest, recommended): CSV export**
1. Run `04_export_for_powerbi.py`.
2. In Databricks, go to **Catalog** > `workspace` > `airline` > volume `exports`.
3. Download each `.csv` file (click the three dots next to it > **Download**). There are 7 files.
4. Save them all in one folder on your computer, for example `Documents\airline-powerbi\data\`. Keep this folder outside your Git folder, or inside `powerbi/data/` which Git ignores.

**Option B (advanced, later): live connection**
Power BI Desktop has an **Azure Databricks** connector. In Databricks open **SQL Warehouses** > your warehouse > **Connection details** to get the server hostname and HTTP path, then create a personal access token under **Settings** > **Developer**. Try this once Option A works.

---

## Step 8: Build the Power BI dashboard (about 2 to 3 hours)

Full instructions, including the DAX measures to copy, are in `powerbi/DASHBOARD_GUIDE.md`. Summary:

1. Open Power BI Desktop > **Get data** > **Text/CSV** > load each gold CSV.
2. Check data types in **Transform data** (numbers as numbers, months as whole numbers).
3. Build 4 pages:
   1. **Executive Overview**: KPI cards (flights, on-time %, avg delay, cancel %), monthly trend line, top 5 worst carriers.
   2. **Carriers**: bar chart of on-time % by airline, table with delay details.
   3. **Routes and Airports**: worst routes table, airport bar chart, slicers.
   4. **Seasons and Causes**: delays by month and season, delay-cause breakdown, time-of-day chart.
4. Add a short text box on each page that says the main finding in one sentence, for example "Evening flights are twice as likely to be late as early morning flights." This is what makes it useful for non-technical users.
5. Save as `powerbi/airline_delay_dashboard.pbix` and take screenshots for the README.

---

## Step 9: Save your work to GitHub (Git basics)

### Inside Databricks (easiest)
1. Open your Git folder in Databricks. Click the **branch name** button at the top (it says `main`).
2. You see the list of changed files.
3. Write a short commit message, for example `Add silver cleaning notebook`.
4. Click **Commit & Push**. Your changes are now on GitHub.

### On your laptop (if you install Git)
```bash
# one time: download the repo
git clone https://github.com/<your-username>/airline-delay-analytics.git
cd airline-delay-analytics

# every time you change something
git status                      # see what changed
git add .                       # stage all changes
git commit -m "Add dashboard screenshots"   # save a snapshot
git push                        # upload to GitHub

# get changes made elsewhere (for example in Databricks)
git pull
```

### Good habits
- Commit small and often, with messages that say **what** changed.
- Never commit passwords, tokens, or large data files. `.gitignore` handles the data files.
- The `.pbix` file is binary, so Git cannot show what changed inside it, but storing it is still fine as long as it stays under about 50 MB. If it gets bigger, keep it out of Git and store screenshots instead.

---

## Step 10: Make it portfolio-ready

1. Fill in the **Key findings** section in `README.md` with your real numbers (the notebooks print them).
2. Add 2 to 4 dashboard screenshots to `docs/images/` and link them in the README.
3. Pin the repo on your GitHub profile (Profile > **Customize your pins**).
4. Résumé bullets you can use once it is done (replace the numbers with yours):
   - "Built a PySpark medallion pipeline (bronze, silver, gold) on Databricks processing 6M+ US flight records to analyze delays by route, carrier and season."
   - "Designed a 4-page Power BI dashboard with DAX KPIs that surfaces on-time performance and delay causes for non-technical stakeholders."

---

## If something goes wrong

| Problem | Fix |
|---|---|
| `PATH_NOT_FOUND` when reading files | Check the volume path in `00_setup.py` matches Catalog > workspace > airline > raw. |
| Upload fails or is slow | Upload the zip instead, or fewer months at a time. |
| A column is not found | Your file has different column names. Run the first cells of `02_silver_clean.py` and compare with `data/README.md`. |
| Daily compute limit reached | Free Edition has a daily quota. Wait until the next day, or use fewer months while testing. |
| Power BI shows numbers as text | In **Transform data**, select the column and set its type to Decimal or Whole Number. |

You can ask me about any step. Tell me where you are stuck and paste the error message.
