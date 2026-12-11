import pandas as pd

from src.config import RAW_CSV, SILICA_OFF_SPEC_LIMIT


def load_raw(path=RAW_CSV):
    """Read the raw export: decimal comma, hourly `date` column."""
    df = pd.read_csv(path, decimal=",", parse_dates=["date"])
    # '% Silica Concentrate' -> 'pct_silica_concentrate', easier to use in DAX
    return df.rename(columns=lambda c: c.replace("%", "pct").lower().replace(" ", "_"))


def to_hourly(df):
    """One row per hour: mean of every column, plus the off-spec flag."""
    hourly = df.groupby("date").mean().reset_index().rename(columns={"date": "datetime"})
    hourly["is_off_spec"] = (hourly["pct_silica_concentrate"] > SILICA_OFF_SPEC_LIMIT).astype(int)
    return hourly
