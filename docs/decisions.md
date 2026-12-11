# Decisions log

Important choices, the alternatives, and why.

## 1. Python 3.12 with pinned, current library versions

- **Chosen:** Python 3.12 and `requirements.txt` pinned to pandas 3.1.2, numpy 2.5.5, matplotlib 3.11.2, jupyter 1.1.1, pytest 9.2.0.
- **Alternatives:** unpinned versions, or pandas 2.x.
- **Why:** pinning makes `pip install -r requirements.txt` give the same result on any laptop. Python 3.12 is already installed. No reason to start a new project on an older major version.

## 2. Parse the decimal comma at read time

- **Chosen:** `pd.read_csv(..., decimal=',', parse_dates=['date'])`.
- **Alternatives:** load as text, then `str.replace(',', '.')` and convert each column.
- **Why:** one argument instead of a conversion loop, and it is faster because pandas parses numbers once. See issue 1 in `issues-log.md`.

## 3. Hour is the base grain, the hourly mean is the hourly value

- **Chosen:** one row per hour, using the mean of all rows in that hour, for process variables and lab values.
- **Alternatives:** keep the 20-second rows, or take the first value of each hour for lab columns.
- **Why:** the `date` column only has hourly resolution, so the 180 rows inside an hour cannot be ordered reliably. Lab values are constant per hour in most hours, so the mean equals the lab value there. For the 310 hours where they vary (issue 3), the mean is a fair summary while the first value would be arbitrary. Implemented in `src/clean.py` (`to_hourly`): 737,453 rows become 4,097 hourly rows.

## 4. Off-spec limit: 3.0% silica

- **Chosen:** an hour is off-spec when its mean % silica concentrate is above 3.0%. Stored once as `SILICA_OFF_SPEC_LIMIT` in `src/config.py`.
- **Alternatives:** the exact 75th percentile of hourly silica (3.01%), or a published commercial spec for iron ore concentrate.
- **Why:** the dataset has no official limit, so any number is an assumption. 3.0% is the 75th percentile rounded, which is easier to explain than 3.01. The rounding moves 7 of 4,097 hours: 1,027 off-spec hours (25.07%) at 3.0 vs 1,020 (24.90%) at 3.01. Because the limit comes from a percentile, roughly a quarter of hours are off-spec by construction. That says nothing about how good the real plant was. Stated in the README.

## 5. No filling of the March gap, no removal of duplicates

- **Chosen:** keep the data as it is. The 318 missing hours stay missing, and the 1,171 duplicate rows stay in.
- **Alternatives:** interpolate the gap, or `drop_duplicates()`.
- **Why:** interpolating 13 days of process data would invent numbers the dashboard then reports as real. Dropping the duplicates changes the hourly silica value in 0 hours (issue 4), so it is code with no effect.

## 6. snake_case column names

- **Chosen:** rename columns at load time, `% Silica Concentrate` to `pct_silica_concentrate`, by replacing `%` with `pct`, lowercasing, and replacing spaces with `_`.
- **Alternatives:** keep the original names.
- **Why:** names with `%` and spaces need quoting everywhere in pandas and DAX. One rename rule, applied in one place, keeps the meaning (`pct_`) and makes the columns easy to type.

## 7. Drivers for the dashboard: the strongest variable of each type

- **Chosen:** 4 factors for the "Drivers" page: Flotation Column 01 Air Flow (r = -0.22), Flotation Column 05 Level (r = -0.19), Amina Flow (r = +0.17) and Ore Pulp pH (r = -0.15). Pearson correlation with hourly % silica concentrate, from `notebooks/02_drivers.ipynb`.
- **Alternatives:** the top 5 by absolute r, which would be 4 per-column air flow and level signals (columns 01, 03, 05, 04) and Amina Flow.
- **Why:** the top 5 by rank repeats the same kind of signal. Taking the strongest variable of each type (air flow, column level, reagent, pulp chemistry) gives a supervisor four different things to look at. All four are weak (r squared at most about 5%, issue 5), and correlation is not causation: they are signals to watch, not proven causes. `pct_iron_concentrate` is excluded because it is the same lab sample as silica, not a process input.

## 8. Star schema with an integer date key

- **Chosen:** two CSVs. `fact_hourly.csv` (4,097 rows, one per hour) and `dim_date.csv` (184 rows, one per day), joined on `date_key`, an integer like `20170310`.
- **Alternatives:** one flat table with all date attributes repeated on every hourly row, or a join on a real date column.
- **Why:** this is the shape Power BI expects. Filters on month or weekday live in the small dimension and flow to the fact table through one relationship. An integer key is the usual warehouse convention and cannot break on date or time zone parsing.

## 9. dim_date covers every calendar day, gap days included

- **Chosen:** `dim_date` runs from 2017-03-10 to 2017-09-09 without holes, 184 days, even though 12 of them have no hourly data.
- **Alternatives:** only the 172 days that have data.
- **Why:** Power BI only accepts "Mark as date table" on a date column with no missing days. Keeping the gap days also makes the March outage visible on a daily axis instead of silently joining 15 March to 29 March.

## 10. Round the fact table to 4 decimals on export

- **Chosen:** `float_format="%.4f"` when writing `fact_hourly.csv`.
- **Alternatives:** write full float precision.
- **Why:** hourly means produce float noise like `55.199999999999996` for a lab value of 55.2. Four decimals is more precision than any sensor in the data has. `is_off_spec` is computed before rounding, and a check after the run found 0 hours where the rounded silica value disagrees with the flag.

## 11. Tests run on a tiny hand-written CSV, not on the real data

- **Chosen:** `tests/test_pipeline.py` writes a 4-row CSV in the raw format (decimal comma in quotes, repeated hours, one day with no data) and checks parsing, one row per hour, the 0/1 flag, and that every `date_key` exists in `dim_date`.
- **Alternatives:** run the tests on the full raw file.
- **Why:** the raw file is not in git, so tests on it would fail on a fresh clone. A small sample runs in seconds and the expected values can be checked by hand.

## 12. The spec limit line in Power BI is a measure, not a column

- **Chosen:** a DAX measure `Silica Limit = 3.0`, plotted as a second line next to `Avg Silica Concentrate`.
- **Alternatives:** export the limit as a column in `fact_hourly.csv`, or use the Analytics pane constant line.
- **Why:** a column would repeat the same number 4,097 times. A measure also shows up in the legend and the tooltip, which a constant line does not always do. The cost: the number now lives in two places (`src/config.py` and the measure). The guide says to change both together.
