import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from tech_job_trends.config import BATCH_SIZE, CLEAN, DATASET, PROCESSED, RAW, SCHEMA
from tech_job_trends.data.cleaning import clean_file
from tech_job_trends.data.mapping import get_field_map
from tech_job_trends.data.sampling import build_dataset


def as_dict(value):
    """Occupation fields can be a dict and a list of dicts"""
    if isinstance(value, list):
        value = value[0] if value else None
    return value or {}


def keep(ad, ad_id, year, source_file):
    occupation = as_dict(ad.get("occupation"))
    return {
        "ad_id": ad_id,
        "headline": ad.get("headline"),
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


def process_file(input_path: Path, output_path: Path) -> int:
    """Stream one input file into one parquet file, BATCH_SIZE rows at a time"""
    year = int(input_path.name[:4])  # 2026-Q1/Q2/Q3 all become 2026
    tmp_path = output_path.with_suffix(".tmp")
    total_ads = 0
    batch = []
    with pq.ParquetWriter(tmp_path, SCHEMA) as writer:
        for line_num, ad in enumerate(read_ads(input_path)):
            batch.append(keep(ad, f"{input_path.stem}-{line_num}", year, input_path.name))
            if len(batch) >= BATCH_SIZE:
                writer.write_table(pa.Table.from_pylist(batch, schema=SCHEMA))
                total_ads += len(batch)
                batch = []
        if batch:
            writer.write_table(pa.Table.from_pylist(batch, schema=SCHEMA))
            total_ads += len(batch)
    tmp_path.rename(output_path)
    return total_ads


def main() -> None:
    if not RAW.exists():
        print(f"No data can be found in: {RAW}")
        return
    PROCESSED.mkdir(parents=True, exist_ok=True)
    CLEAN.mkdir(parents=True, exist_ok=True)

    for raw_path in sorted(RAW.glob("*.jsonl")):
        processed_path = PROCESSED / f"{raw_path.stem}.parquet"
        if processed_path.exists():
            print(f"{raw_path.name}: already processed, skipping")
        else:
            print(f"Processing {raw_path.name}...")
            total_ads = process_file(raw_path, processed_path)
            print(f"{raw_path.name}: {total_ads} ads")

        clean_path = CLEAN / f"{raw_path.stem}.parquet"
        if clean_path.exists():
            print(f"{raw_path.name}: already cleaned, skipping")
        else:
            print(f"Cleaning {raw_path.name}...")
            stats = clean_file(processed_path, clean_path)
            print(f"{raw_path.name}: kept {stats['kept']} of {stats['total']} "
                  f"({stats['empty']} empty, {stats['duplicates']} duplicates)")

    # Sample each year and write everything to one file
    clean_paths = sorted(CLEAN.glob("*.parquet"))
    total_ads = build_dataset(clean_paths, DATASET, get_field_map())
    print(f"Wrote {len(clean_paths)} samples to {DATASET.name}: {total_ads} ads")


if __name__ == "__main__":
    main()
