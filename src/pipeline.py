"""Run everything: python -m src.pipeline"""
from src.clean import load_raw, to_hourly
from src.config import PROCESSED_DIR
from src.export import export


def main():
    raw = load_raw()
    hourly = to_hourly(raw)
    fact, dim = export(hourly)
    print(f"raw rows: {len(raw):,} -> hourly rows: {len(fact):,}")
    print(f"off-spec hours: {fact['is_off_spec'].sum():,} ({fact['is_off_spec'].mean():.2%})")
    print(f"dim_date days: {len(dim)} ({dim['date'].min()} to {dim['date'].max()})")
    print(f"written to {PROCESSED_DIR}")


if __name__ == "__main__":
    main()
