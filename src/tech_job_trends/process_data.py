import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from tech_job_trends.config import BATCH_SIZE, CLEAN, PROCESSED, RAW, SCHEMA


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


def nonempty(texts: pa.Array) -> np.ndarray:
    """True where the text is not null, empty or whitespace only"""
    mask = pc.and_kleene(pc.is_valid(texts), pc.not_equal(pc.utf8_trim_whitespace(texts), ""))
    return pc.fill_null(mask, False).to_numpy(zero_copy_only=False)


def dedup_hash(texts: pa.Array) -> np.ndarray:
    """64-bit hash of the text lowercased with all whitespace removed,
    so texts that only differ in case or spacing get the same hash"""
    texts = pc.utf8_lower(texts)
    for whitespace in (" ", "\n", "\r", "\t", "\xa0"):
        texts = pc.replace_substring(texts, whitespace, "")
    return pd.util.hash_array(texts.to_numpy(zero_copy_only=False))


def clean_file(input_path: Path, output_path: Path) -> dict:
    """Drop ads with an empty headline or description, and duplicate descriptions"""
    parquet_file = pq.ParquetFile(input_path)

    # Pass 1: small per-row values only (no texts kept in memory)
    parts = []
    for row_group in range(parquet_file.num_row_groups):
        table = parquet_file.read_row_group(
            row_group, columns=["headline", "description", "publication_date"]
        )
        descriptions = table["description"].combine_chunks()
        parts.append(pd.DataFrame({
            "date": table["publication_date"].to_pandas(),
            "nonempty": nonempty(table["headline"].combine_chunks()) & nonempty(descriptions),
            "hash": dedup_hash(descriptions),
        }))
    rows = pd.concat(parts, ignore_index=True)
    total_ads = len(rows)

    kept = rows[rows["nonempty"]].sort_values("date", kind="stable")
    num_empty = total_ads - len(kept)
    kept = kept[~kept["hash"].duplicated()]
    keep_mask = np.zeros(total_ads, dtype=bool)
    keep_mask[kept.index.to_numpy()] = True

    # Pass 2: copy the kept rows, row group by row group
    tmp_path = output_path.with_suffix(".tmp")
    offset = 0
    with pq.ParquetWriter(tmp_path, parquet_file.schema_arrow) as writer:
        for row_group in range(parquet_file.num_row_groups):
            table = parquet_file.read_row_group(row_group)
            row_group_mask = keep_mask[offset:offset + table.num_rows]
            offset += table.num_rows
            writer.write_table(table.filter(pa.array(row_group_mask)))
    tmp_path.rename(output_path)

    return {
        "total": total_ads,
        "empty": num_empty,
        "duplicates": total_ads - num_empty - len(kept),
        "kept": len(kept),
    }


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


if __name__ == "__main__":
    main()
