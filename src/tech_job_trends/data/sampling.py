from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from tech_job_trends.config import SEED, TECH_FIELD
from tech_job_trends.data.cleaning import write_rows


def sample_file(input_path: Path, output_path: Path, field_map: dict[str, str]) -> dict:
    """Keep all Data/IT ads plus an equally large random sample of other ads."""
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

    # Pass 2: copy the kept rows with the new columns
    write_rows(parquet_file, keep_mask, output_path,
               extra_columns={"field": field.to_numpy(dtype=object), "is_tech": is_tech})

    return {
        "total": len(table),
        "unmapped": int((~has_field).sum()),
        "tech": len(tech_rows),
        "other": len(sampled_rows),
    }


def merge_files(input_paths: list[Path], output_path: Path) -> int:
    tmp_path = output_path.with_suffix(".tmp")
    total_ads = 0
    with pq.ParquetWriter(tmp_path, pq.read_schema(input_paths[0])) as writer:
        for path in input_paths:
            table = pq.read_table(path)
            writer.write_table(table)
            total_ads += table.num_rows
    tmp_path.rename(output_path)
    return total_ads
