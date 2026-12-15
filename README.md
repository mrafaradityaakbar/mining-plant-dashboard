# Mining Plant Performance Dashboard

[![CI](https://github.com/mrafaradityaakbar/mining-plant-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/mrafaradityaakbar/mining-plant-dashboard/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![pandas](https://img.shields.io/badge/pandas-3.1-150458)
![Power BI](https://img.shields.io/badge/Power%20BI-dashboard-F2C811)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

A Power BI dashboard for the supervisor of an iron ore flotation plant. It answers three questions about concentrate quality, day by day:

1. **How is quality?** Average % silica in the concentrate per day, against an off-spec limit.
2. **How often is it bad?** The share of hours where silica is above the limit.
3. **Why?** Which process variables move together with silica.

In one sentence: *the dashboard tells a supervisor whether today's quality is safe, how often the plant goes off-spec, and which process factors are most related to it.*

Python cleans 737,453 raw sensor rows into an hourly star schema, and Power BI builds the report on top of it. The project focuses on BI work: data cleaning, simple dimensional modeling, DAX and data storytelling.

### Scope

- Smallest grain is one hour. The main view is one day.
- Out of scope on purpose: machine learning or prediction, shift-level analysis, a database server (the output is CSV files read by Power BI), and complex DAX time intelligence (YTD, same period last year).

## Dashboard

![Quality Overview page](images/quality_overview.png)

![Drivers page](images/drivers.png)

No Power BI Desktop? See both pages in the [PDF export](powerbi/MiningPlantDashboard.pdf).

| Page | Contents |
| ---- | -------- |
| Quality Overview | KPI cards (avg silica, % off-spec hours, avg iron), daily silica line with the 3.0% limit, date and month slicers |
| Drivers | Scatter plots of silica against the 4 chosen process factors, daily reagent flows (starch and amina), top 10 days by off-spec hours |

### Open the report

The report is saved as a Power BI project (`.pbip`): the model and visuals are plain text files, and no data is stored in the repository.

1. Run the pipeline to create `data/processed/fact_hourly.csv` and `data/processed/dim_date.csv` (see [docs/powerbi-guide.md](docs/powerbi-guide.md), step 0).
2. Open `powerbi/MiningPlantDashboard.pbip` in Power BI Desktop.
3. **Transform data > Edit parameters**, set `DataFolder` to the full path of your `data\processed\` folder, then **Refresh**.

To build the same report from scratch instead, follow [docs/powerbi-guide.md](docs/powerbi-guide.md).

## Dataset

[Quality Prediction in a Mining Process](https://www.kaggle.com/datasets/edumagalhaes/quality-prediction-in-a-mining-process) on Kaggle. Real process data from an iron ore flotation plant in Brazil, March to September 2017.

- 737,453 rows, 24 columns: feed assays (% iron, % silica), reagent flows (starch, amina), ore pulp flow, pH and density, air flow and froth level of 7 flotation columns, and the lab result of the concentrate (% iron, % silica).
- Sensor readings every 20 seconds (180 rows per hour), but the timestamp only has hourly resolution.
- Numbers use a decimal comma (`"55,2"`).

License: CC0: Public Domain. The raw file is not in this repository. Download it from Kaggle and save it as `data/raw/MiningProcess_Flotation_Plant_Database.csv`.

## Architecture

```mermaid
flowchart LR
    A[/"Raw CSV<br/>737,453 rows, 20 s sampling"/] -->|src/clean.py<br/>decimal comma, hourly mean,<br/>off-spec flag| B[Hourly table<br/>4,097 rows]
    B -->|src/export.py| C[/"fact_hourly.csv"/]
    B -->|src/export.py| D[/"dim_date.csv"/]
    C --> E[Power BI<br/>DAX measures, 2 pages]
    D --> E
```

Star schema: `fact_hourly` (one row per hour, all process averages, lab values and `is_off_spec`) joins `dim_date` (one row per calendar day) on an integer `date_key` like `20170310`.

## How to run

Windows PowerShell, Python 3.12:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.pipeline
.\.venv\Scripts\python.exe -m pytest
```

The pipeline takes about 12 seconds and prints:

```
raw rows: 737,453 -> hourly rows: 4,097
off-spec hours: 1,027 (25.07%)
dim_date days: 184 (2017-03-10 to 2017-09-09)
```

The tests (`tests/test_pipeline.py`) run on a small hand-written CSV, so they pass without the raw data.

## Project structure

```
src/
  config.py      paths and the off-spec limit (one place)
  clean.py       load the raw CSV, aggregate to one row per hour, flag off-spec hours
  export.py      build fact_hourly and dim_date, write CSVs
  pipeline.py    runs everything: python -m src.pipeline
notebooks/
  01_eda.ipynb       profiling: types, gaps, rows per hour, lab value behaviour, silica distribution
  02_drivers.ipynb   correlation of silica with process variables
tests/           pytest
docs/
  decisions.md   every important choice, alternatives and reasons
  issues-log.md  issues found while building, cause, fix and lesson
  powerbi-guide.md
powerbi/         Power BI project (.pbip): semantic model in TMDL, report in PBIR, plus PDF export
images/          dashboard screenshots
```

## Key insights

All numbers come from the pipeline output (4,097 hours on 172 days).

- **Average quality is inside the limit, but a quarter of hours are not.** Mean silica in the concentrate is 2.33% and mean iron is 65.05%. Still, 1,027 hours (25.07%) are above 3.0%.
- **Quality improved sharply mid-year.** The off-spec share fell from 37.5% of hours in April to 13.1% in June, then climbed back to 20.4% in August and 34.3% in the first 9 days of September.
- **Bad days cluster.** 37 of 172 days had no off-spec hour at all, while 27 days had a daily average above 3.0%. On 2017-04-01 and 2017-09-05 every one of the 24 hours was off-spec.
- **No single process variable explains silica.** The strongest correlation is Flotation Column 01 Air Flow at r = -0.22, which explains about 5% of the variance. The dashboard shows four weak signals to watch: Column 01 Air Flow (-0.22), Column 05 Level (-0.19), Amina Flow (+0.17) and Ore Pulp pH (-0.15).

## Challenges during the project

Problems met while building, with cause and fix. Full log in [docs/issues-log.md](docs/issues-log.md), design choices in [docs/decisions.md](docs/decisions.md).

| Challenge | Cause | How it was handled |
| --------- | ----- | ------------------ |
| Every column loaded as text | Decimal comma inside quotes (`"55,2"`) | Read with `decimal=','`, checked `dtypes` right after loading |
| 13-day hole in the data | 318 hours missing, 2017-03-16 06:00 to 2017-03-29 11:00, cause not documented | Not filled, so no invented data. `dim_date` keeps the empty days so the gap shows on a daily axis |
| Lab values change inside an hour | % silica concentrate is constant per hour in 3,787 hours, but has a different value on every row in 310 hours | One value per hour from the hourly mean, instead of an arbitrary first value |
| 1,171 duplicate rows | They sit in only 15 hours, often whole hours of identical rows, which looks like a frozen sensor feed | Kept. Removing them changes the hourly silica value in 0 hours |
| No strong driver of silica | Every process variable correlates weakly (strongest r = -0.22, about 5% of variance) | Shown as signals to watch, not causes, with the r value on each chart |
| Float noise in the CSV (`55.199999999999996`) | Binary floating point after averaging | Rounded to 4 decimals on export, checked that no off-spec flag changed |

## Limitations

- **The 3.0% off-spec limit is an assumption**, not the plant's real specification. It is the rounded 75th percentile of hourly silica, so about 25% of hours are off-spec by construction. With a real contract limit the KPI would change.
- **Correlation is not causation.** The driver correlations are weak (|r| ≤ 0.22), same-hour, and one variable at a time. They do not show lagged effects (a reagent change shows up in the lab result later) or interactions between variables.
- **One plant, 2017, Brazil.** Six months of data from a single plant. The patterns may not hold for another plant, ore body or season.
- **Data gaps and quality issues:** 12 days with no data in March, lab values that look filled in for 310 hours, and hours where the sensor feed was frozen.
- **Hourly grain only.** The timestamp has no minutes, so the 20-second readings cannot be ordered within an hour. No shift-level analysis.
- **No live data.** The dashboard reads static CSVs. Refreshing means running the pipeline again.
- **The limit lives in two places.** `SILICA_OFF_SPEC_LIMIT` in `src/config.py` and the `Silica Limit` DAX measure must be changed together.
- **Correlation values in chart titles are static.** They come from `notebooks/02_drivers.ipynb` and must be updated by hand if the data changes.

## License

Code under the [MIT License](LICENSE). The dataset is CC0: Public Domain and is not included in this repository.

## Author

Muhammad Rafa Raditya Akbar, Computer Science (Database Technology), BINUS University. GitHub: [mrafaradityaakbar](https://github.com/mrafaradityaakbar)
