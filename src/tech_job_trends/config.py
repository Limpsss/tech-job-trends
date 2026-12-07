from pathlib import Path

import pyarrow as pa

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"  # all ads, one parquet per raw file
CLEAN = DATA / "clean"  # empty ads removed + deduplicated, one parquet per raw file
BATCH_SIZE = 50000
LEGACY_ID_PATH = DATA / "legacy_id.json"  # occupation taxonomy incl. legacy ids

# Explicit schema so every batch gets the same column types
SCHEMA = pa.schema(
    [
        ("ad_id", pa.string()),
        ("headline", pa.string()),
        ("description", pa.string()),
        ("publication_date", pa.string()),
        ("occupation", pa.string()),
        ("occupation_legacy_id", pa.string()),
        ("occupation_group", pa.string()),
        ("occupation_field", pa.string()),
        ("year", pa.int16()),
        ("source_file", pa.string()),
    ]
)
