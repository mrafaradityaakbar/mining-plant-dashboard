import pandas as pd

from src.clean import load_raw, to_hourly
from src.export import build_dim_date, build_fact

# Same layout as the raw export: decimal comma inside quotes, several rows per hour.
SAMPLE_CSV = """date,% Iron Feed,% Silica Concentrate
2017-03-10 01:00:00,"55,2","1,31"
2017-03-10 01:00:00,"55,2","1,31"
2017-03-10 02:00:00,"55,2","3,5"
2017-03-12 05:00:00,"50,1","2,9"
"""


def sample(tmp_path):
    path = tmp_path / "raw.csv"
    path.write_text(SAMPLE_CSV)
    return load_raw(path)


def test_decimal_comma_is_parsed(tmp_path):
    df = sample(tmp_path)
    assert df["pct_iron_feed"].dtype == float
    assert df["pct_silica_concentrate"].tolist() == [1.31, 1.31, 3.5, 2.9]


def test_one_row_per_hour(tmp_path):
    hourly = to_hourly(sample(tmp_path))
    assert len(hourly) == 3
    assert hourly["datetime"].is_unique


def test_off_spec_flag_is_binary(tmp_path):
    hourly = to_hourly(sample(tmp_path))
    assert set(hourly["is_off_spec"]) <= {0, 1}
    assert hourly["is_off_spec"].tolist() == [0, 1, 0]  # limit 3.0


def test_every_date_key_exists_in_dim_date(tmp_path):
    hourly = to_hourly(sample(tmp_path))
    fact, dim = build_fact(hourly), build_dim_date(hourly)
    assert fact["date_key"].isin(dim["date_key"]).all()
    assert len(dim) == 3  # 10, 11 (no data) and 12 March
