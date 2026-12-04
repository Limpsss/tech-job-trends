import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

RAW = Path("data/raw")
PROCESSED = Path("data/processed")
BATCH_SIZE = 50000

# Explicit schema so every batch gets the same column types
SCHEMA = pa.schema(
    [
        ("id", pa.string()),
        ("headline", pa.string()),
        ("source_type", pa.string()),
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


def as_dict(value):
    """Occupation fields can be a dict and a list of dicts"""
    if isinstance(value, list):
        value = value[0] if value else None
    return value or {}


def keep(ad, year, source_file):
    occupation = as_dict(ad.get("occupation"))
    return {
        "id": str(ad["id"]) if ad.get("id") is not None else None,
        "headline": ad.get("headline"),
        "source_type": ad.get("source_type"),
        "description": (ad.get("description") or {}).get("text"),
        "publication_date": ad.get("publication_date"),
        "occupation": occupation.get("label"),
        "occupation_legacy_id": occupation.get("legacy_ams_taxonomy_id"),
        "occupation_group": as_dict(ad.get("occupation_group")).get("label"),
        "occupation_field": as_dict(ad.get("occupation_field")).get("label"),
        "year": year,
        "source_file": source_file,
    }


def read_ads(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def process_file(path: Path, out_path: Path) -> int:
    """Stream one input file into one parquet file, BATCH_SIZE rows at a time"""
    year = int(path.name[:4])  # 2026-Q1/Q2/Q3 all become 2026
    tmp_path = out_path.with_suffix(".tmp")
    total_ads = 0
    batch = []
    with pq.ParquetWriter(tmp_path, SCHEMA) as writer:
        for ad in read_ads(path):
            batch.append(keep(ad, year, path.name))
            if len(batch) >= BATCH_SIZE:
                writer.write_table(pa.Table.from_pylist(batch, schema=SCHEMA))
                total_ads += len(batch)
                batch = []
        if batch:
            writer.write_table(pa.Table.from_pylist(batch, schema=SCHEMA))
            total_ads += len(batch)
    tmp_path.rename(out_path)
    return total_ads


def main() -> None:
    PROCESSED.mkdir(exist_ok=True)
    if RAW.exists():
        files = sorted(RAW.glob("*.jsonl"))
    else:
        print(f"No data can be found in: {RAW}")
        return
    
    for path in files:
        output_path = PROCESSED / f"{path.stem}.parquet"
        if output_path.exists():
            print(f"{path.name}: already done, skipping")
            continue
        total_ads = process_file(path, output_path)
        print(f"{path.name}: {total_ads} ads")

    

if __name__ == "__main__":
    main()
