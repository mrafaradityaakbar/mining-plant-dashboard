import pandas as pd

from src.config import PROCESSED_DIR


def build_fact(hourly):
    """Hourly fact table with a YYYYMMDD integer key that joins to dim_date."""
    fact = hourly.copy()
    fact.insert(1, "date_key", fact["datetime"].dt.strftime("%Y%m%d").astype(int))
    fact.insert(2, "hour", fact["datetime"].dt.hour)
    return fact


def build_dim_date(hourly):
    """One row per calendar day from first to last day, gap days included.
    Power BI needs a date table without missing days to mark it as a date table."""
    dates = pd.date_range(hourly["datetime"].min().normalize(), hourly["datetime"].max().normalize(), freq="D")
    return pd.DataFrame({
        "date_key": dates.strftime("%Y%m%d").astype(int),
        "date": dates.date,
        "day": dates.day,
        "month": dates.month,
        "month_name": dates.month_name(),
        "week": dates.isocalendar().week.to_numpy(),
        "weekday_name": dates.day_name(),
    })


def export(hourly, out_dir=PROCESSED_DIR):
    out_dir.mkdir(parents=True, exist_ok=True)
    fact, dim = build_fact(hourly), build_dim_date(hourly)
    # 4 decimals: drops float noise like 55.199999999999996, more precision than any sensor here
    fact.to_csv(out_dir / "fact_hourly.csv", index=False, float_format="%.4f")
    dim.to_csv(out_dir / "dim_date.csv", index=False)
    return fact, dim
