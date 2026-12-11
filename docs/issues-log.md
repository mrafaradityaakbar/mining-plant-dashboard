# Issues log

Issues found while building the project, written down when they happened. Each entry: what happened, cause, fix, lesson.

## 1. Every column loads as text

- **What happened:** a default `pd.read_csv` on the raw file returns all 24 columns as `str`, including numeric columns like `% Silica Concentrate`.
- **Cause:** the file uses a decimal comma inside quotes (`"55,2"`), the Brazilian/European format. pandas expects a decimal point.
- **Fix:** read with `decimal=','` and `parse_dates=['date']`. All 23 numeric columns then load as `float64` and `date` as `datetime64`.
- **Lesson:** check `dtypes` right after loading. A numeric column stored as text will not throw an error, it just breaks every calculation after it.

## 2. A 13-day hole in March

- **What happened:** the data runs from 2017-03-10 01:00 to 2017-09-09 23:00, which is 4,415 hourly slots, but only 4,097 hours are present. All 318 missing hours sit in one block, 2017-03-16 06:00 to 2017-03-29 11:00. That is 12 calendar days with no data at all, out of 184.
- **Cause:** not documented in the dataset. Most likely a plant stop or a logging outage.
- **Fix:** not filled. Inventing 13 days of process data would be worse than showing the gap. The hourly table simply has no rows for those hours, and the daily chart in Power BI will show it as a break.
- **Lesson:** count expected vs present periods instead of trusting the first and last date.

## 3. Lab values that change inside an hour

- **What happened:** `% Iron Feed` and `% Silica Feed` have exactly one value per hour in all 4,097 hours, as expected for an hourly lab assay. `% Silica Concentrate` does not: 310 hours have more than one value, and those hours have up to 180 distinct values (one per row). `% Iron Concentrate` has the same pattern in 216 hours.
- **Cause:** not documented. The values look filled in row by row for those hours (for example by interpolation between lab samples), not measured every 20 seconds.
- **Fix:** take the mean per hour (`src/clean.py`, `to_hourly`). For the 3,787 normal hours this is exactly the lab value; for the other 310 it gives one representative number.
- **Lesson:** "lab values change once per hour" was an assumption going in. Checking `nunique` per hour proved it is true for most hours but not all.

## 4. Duplicate rows and incomplete hours

- **What happened:** 1,171 rows are exact duplicates of another row. Also, 2 hours do not have the usual 180 rows: 2017-03-10 01:00 has 174 and 2017-04-10 00:00 has 179. All other 4,095 hours have exactly 180 rows (one every 20 seconds).
- **Cause:** not documented. The 174-row hour is the very first hour of the file, so logging probably started mid-hour.
- **Fix:** kept as they are. A closer look showed the duplicates to sit in only 15 hours on 7 days, and some of those hours (for example 2017-07-11 07:00 to 09:00) have all 180 rows identical. That looks like a frozen sensor feed, not a double export. Dropping them changes the hourly silica value in 0 hours, so removing them adds code without changing the output.
- **Lesson:** the 180 rows per hour check is a cheap way to validate the 20-second sampling claim. Before dropping duplicates, look at where they are: here they were a symptom (frozen data), not noise.

## 5. Every process variable correlates only weakly with silica

- **What happened:** in `notebooks/02_drivers.ipynb`, the strongest Pearson correlation between an hourly process input and hourly % silica concentrate is -0.22 (Flotation Column 01 Air Flow). Most inputs are below 0.1 in absolute value.
- **Cause:** silica in the concentrate depends on many variables at once, and on lags (a change in reagent dosing shows up in the lab result later). A single-variable, same-hour correlation cannot capture that.
- **Fix:** still pick drivers for the dashboard, but present them as "weak signals worth watching", not as root causes. Stated in the README limitations. Lagged or multivariate analysis is out of scope (no ML in this project).
- **Lesson:** an r of 0.22 means the variable explains about 5% of the variance (r squared). Report the number, do not oversell it.

## 6. Float noise in the exported CSV

- **What happened:** the first export of `fact_hourly.csv` had values like `55.199999999999996` and `66.90999999999998` where the lab value is 55.2 and 66.91.
- **Cause:** binary floating point. The mean of 174 copies of 55.2 is not exactly 55.2 in binary, and `to_csv` writes every digit.
- **Fix:** `float_format="%.4f"` on export. Checked afterwards that rounding does not flip `is_off_spec` for any hour (0 mismatches).
- **Lesson:** look at the actual output file, not just the DataFrame summary. Noise like this ends up on KPI cards in Power BI.
