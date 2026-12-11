from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = ROOT / "data" / "raw" / "MiningProcess_Flotation_Plant_Database.csv"
PROCESSED_DIR = ROOT / "data" / "processed"

# Assumption, not an official plant spec: an hour is off-spec when its mean % silica
# in the concentrate is above this. 3.0 is the rounded 75th percentile (3.01) of the
# hourly values. See docs/decisions.md.
SILICA_OFF_SPEC_LIMIT = 3.0
