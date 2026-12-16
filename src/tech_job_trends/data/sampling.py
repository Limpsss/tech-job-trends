from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from tech_job_trends.config import SCHEMA, SEED, TECH_FIELD

DATASET_SCHEMA = SCHEMA.append(pa.field("field", pa.string())).append(pa.field("is_tech", pa.bool_()))


def sample_file(input_path: Path, field_map: dict[str, str]) -> tuple[pa.Table, dict]:
    """Return all Data/IT ads plus an equally large random sample of other ads, and the counts"""
    parquet_file = pq.ParquetFile(input_path)

    # Pass 1: only the occupation columns, to decide which rows to keep
    table = parquet_file.read(columns=["occupation_field", "occupation_legacy_id"]).to_pandas()
    field = table["occupation_field"].fillna(table["occupation_legacy_id"].map(field_map))
    is_tech = field.eq(TECH_FIELD).to_numpy()
    has_field = field.notna().to_numpy()

    tech_rows = np.flatnonzero(is_tech)
    other_rows = np.flatnonzero(has_field & ~is_tech)
    rng = np.random.default_rng(SEED)
    sampled_rows = rng.choice(other_rows, size=min(len(tech_rows), len(other_rows)), replace=False)

    keep_mask = np.zeros(len(table), dtype=bool)
    keep_mask[tech_rows] = True
    keep_mask[sampled_rows] = True

    # Pass 2: read the kept rows, one row group at a time so only they stay in memory
    parts = []
    offset = 0
    for row_group in range(parquet_file.num_row_groups):
        part = parquet_file.read_row_group(row_group)
        num_rows = part.num_rows
        parts.append(part.filter(pa.array(keep_mask[offset:offset + num_rows])))
        offset += num_rows

    kept_field = field.to_numpy(dtype=object)[keep_mask]
    sample = (
        pa.concat_tables(parts)
        .append_column("field", pa.array(kept_field, type=pa.string(), from_pandas=True))
        .append_column("is_tech", pa.array(is_tech[keep_mask]))
    )
    return sample, {
        "total": len(table),
        "unmapped": int((~has_field).sum()),
        "tech": len(tech_rows),
        "other": len(sampled_rows),
    }


def build_dataset(input_paths: list[Path], output_path: Path, field_map: dict[str, str]) -> int:
    """Sample each cleaned file and write all samples to one file"""
    tmp_path = output_path.with_suffix(".tmp")
    total_ads = 0
    with pq.ParquetWriter(tmp_path, DATASET_SCHEMA) as writer:
        for path in input_paths:
            print(f"Sampling {path.name}...")
            sample, stats = sample_file(path, field_map)
            writer.write_table(sample)
            total_ads += sample.num_rows
            print(f"{path.name}: {stats['tech']} tech + {stats['other']} other "
                  f"({stats['unmapped']} of {stats['total']} unmapped, dropped)")
    tmp_path.rename(output_path)
    return total_ads
