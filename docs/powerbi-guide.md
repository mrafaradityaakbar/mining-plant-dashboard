# Power BI build guide

Step-by-step guide to build the dashboard from the two CSVs the pipeline produces. The result has two pages: "Quality Overview" and "Drivers".

The finished report is already in `powerbi/MiningPlantDashboard.pbip` (see "Open the report" in the README). This guide rebuilds it from an empty report.

## 0. Prepare the data

Run the pipeline from the repository folder (PowerShell):

```powershell
.\.venv\Scripts\python.exe -m src.pipeline
```

This writes two files to `data/processed/`:

- `fact_hourly.csv`: 4,097 rows, one per hour
- `dim_date.csv`: 184 rows, one per day (2017-03-10 to 2017-09-09)

## 1. Set the locale before importing

The CSVs use a dot as decimal separator (`55.2`). If Windows or Power BI uses a regional setting with a decimal comma (for example Indonesian), Power BI can read the dot as a thousands separator and turn `55.2` into `552`. Set the locale first:

1. Open Power BI Desktop with an empty report.
2. **File > Options and settings > Options**.
3. Under **Current File**, choose **Regional Settings**.
4. Set **Locale for import** to **English (United States)** and click OK.

Check after importing: `pct_silica_concentrate` should range from about 0.6 to 5.5. Values in the hundreds mean the locale was not applied.

## 2. Import the two CSVs

1. **Home > Get data > Text/CSV**, select `data/processed/fact_hourly.csv`.
2. Click **Transform Data** (not Load) to check the column types in Power Query:
   - `datetime`: Date/Time
   - `date_key`, `hour`, `is_off_spec`: Whole Number
   - All other columns (process and lab values): Decimal Number
3. Repeat for `dim_date.csv`:
   - `date_key`, `day`, `month`, `week`: Whole Number
   - `date`: Date
   - `month_name`, `weekday_name`: Text
4. **Close & Apply**.

## 3. Relationship and date table

1. Open **Model view** (the diagram icon on the left).
2. If Power BI did not create the relationship automatically, drag `fact_hourly[date_key]` onto `dim_date[date_key]`.
3. Make sure the relationship is **Many to one (\*:1)** from `fact_hourly` to `dim_date`, with cross filter direction **Single**. Filters flow from dates to hours, not the other way.
4. Select the `dim_date` table, then **Table tools > Mark as date table** and choose the `date` column. This works because `dim_date` has every day with no gaps, including the 12 days without data (see decision 9 in `docs/decisions.md`).
5. To sort months in calendar order instead of alphabetically: select `dim_date[month_name]`, then **Column tools > Sort by column > month**.

## 4. DAX measures

Right-click the `fact_hourly` table > **New measure**, and create them one by one.

```DAX
Avg Silica Concentrate = AVERAGE ( fact_hourly[pct_silica_concentrate] )
```
Average % silica in the concentrate. One row is one hour, so every hour has the same weight.

```DAX
Avg Iron Concentrate = AVERAGE ( fact_hourly[pct_iron_concentrate] )
```
Average % iron in the concentrate, the "good" side of quality.

```DAX
Off-spec Hours = SUM ( fact_hourly[is_off_spec] )
```
Number of hours with silica above the 3.0% limit. SUM works because `is_off_spec` is only 0 or 1.

```DAX
% Off-spec Hours = DIVIDE ( [Off-spec Hours], COUNTROWS ( fact_hourly ) )
```
Share of hours that are off-spec. DIVIDE returns blank instead of an error when a filter leaves zero hours. Format this measure as **Percentage** (Measure tools > Format).

```DAX
Avg Starch Flow = AVERAGE ( fact_hourly[starch_flow] )
```
Average starch flow (the depressant reagent that keeps iron down).

```DAX
Avg Amina Flow = AVERAGE ( fact_hourly[amina_flow] )
```
Average amina flow (the collector reagent that floats silica).

```DAX
Silica Limit = 3.0
```
The off-spec limit, used to draw the limit line on the chart. It **must match** `SILICA_OFF_SPEC_LIMIT` in `src/config.py`. Change both together.

Format the four average measures and `Silica Limit` with 2 decimals.

## 5. Page 1: "Quality Overview"

Rename the first page to `Quality Overview`.

**KPI cards** (Card visual, three of them), placed in a row at the top:

1. `Avg Silica Concentrate`
2. `% Off-spec Hours`
3. `Avg Iron Concentrate`

**Daily silica line chart:**

1. **Line chart** visual.
2. X-axis: `dim_date[date]`. Click the arrow on the field and choose `date` (not `Date Hierarchy`) so the axis is daily.
3. Y-axis: `Avg Silica Concentrate` and `Silica Limit`.
4. Title: "Daily average % silica vs off-spec limit (3.0%)".
5. Check 16 to 29 March, where there is no data (outage). If the line connects straight across the gap, add a small **Text box** next to the chart: "No data 16 to 29 March 2017". Otherwise the data looks complete when it is not.

**Slicers:**

1. **Slicer** on `dim_date[date]`, style **Between** (date range).
2. A second **Slicer** on `dim_date[month_name]`, list or dropdown.

Check: moving the date slicer must change the three cards and the line chart. If it does not, the relationship from step 3 is wrong.

## 6. Page 2: "Drivers"

Add a new page and name it `Drivers`. The factors come from `notebooks/02_drivers.ipynb` (see decision 7 in `docs/decisions.md`).

**Silica vs top factors (scatter):**

1. **Scatter chart** visual.
2. Values (or Details): `fact_hourly[datetime]`. This makes each point one hour. Without it, Power BI collapses everything into a single point.
3. X-axis: `flotation_column_01_air_flow`, aggregation **Average**.
4. Y-axis: `pct_silica_concentrate`, aggregation **Average**.
5. Title: "% silica vs Column 01 air flow (r = -0.22)".
6. Copy the visual three times and change the X-axis:
   - `flotation_column_05_level`, title with r = -0.19
   - `amina_flow`, title with r = +0.17
   - `ore_pulp_ph`, title with r = -0.15
7. Add a **Text box**: "Correlations are weak (|r| ≤ 0.22) and do not prove cause and effect. These are signals to watch, not root causes."

The r values in the titles come from the notebook, not from Power BI. Update them by hand if the data changes.

**Daily reagent line chart:**

1. **Line chart** visual.
2. X-axis: `dim_date[date]` (not the hierarchy).
3. Y-axis: `Avg Starch Flow`.
4. Secondary y-axis: `Avg Amina Flow`. A second axis is needed because the scales differ a lot: starch averages about 2,900 and amina about 490. On one axis the amina line would look flat.

**Top 10 days by off-spec hours (table):**

1. **Table** visual with `dim_date[date]`, `Off-spec Hours`, `% Off-spec Hours`, `Avg Silica Concentrate`.
2. Sort by `Off-spec Hours`, largest first (click the column header).
3. Limit to 10 days: in the **Filters pane**, open the `date` filter for this visual, Filter type **Top N**, Show items **Top 10**, By value `Off-spec Hours`, then **Apply filter**.

## 7. Save, export to PDF, screenshots

1. **File > Save as**, choose **Power BI project files (*.pbip)**, and save to `powerbi/MiningPlantDashboard.pbip`.
2. **File > Export > Export to PDF**, save as `powerbi/MiningPlantDashboard.pdf`. The README links to this file for readers without Power BI Desktop.
3. Take a screenshot of each page with **Win + Shift + S** (canvas area only) and save them as:
   - `images/quality_overview.png`
   - `images/drivers.png`

   The README loads the screenshots from these file names.

Note: a `.pbip` project keeps the imported data only in `.pbi/cache.abf`, which `powerbi/.gitignore` excludes, so no data reaches the repository. Saving also writes your local `DataFolder` path into `expressions.tmdl`: check that file before committing.
