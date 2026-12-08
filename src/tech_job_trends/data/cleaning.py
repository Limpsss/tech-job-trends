from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq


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

    # Pass 2: copy the kept rows
    write_rows(parquet_file, keep_mask, output_path)

    return {
        "total": total_ads,
        "empty": num_empty,
        "duplicates": total_ads - num_empty - len(kept),
        "kept": len(kept),
    }


def write_rows(
    parquet_file: pq.ParquetFile,
    keep_mask: np.ndarray,
    output_path: Path,
    extra_columns: dict[str, np.ndarray] | None = None,
) -> None:
    """Copy the rows where keep_mask is True to output_path, one row group at a time.
    extra_columns: new columns with one value per row of the input file."""
    # Convert each extra column once, so it gets the same type in every row group
    # (an all-null column would otherwise get type null instead of string)
    extra_arrays = {}
    for name, values in (extra_columns or {}).items():
        array = pa.array(values, from_pandas=True)  # NaN -> null
        if pa.types.is_null(array.type):
            array = array.cast(pa.string())
        extra_arrays[name] = array

    schema = parquet_file.schema_arrow
    for name, array in extra_arrays.items():
        schema = schema.append(pa.field(name, array.type))

    tmp_path = output_path.with_suffix(".tmp")
    offset = 0
    with pq.ParquetWriter(tmp_path, schema) as writer:
        for row_group in range(parquet_file.num_row_groups):
            table = parquet_file.read_row_group(row_group)
            num_rows = table.num_rows
            for name, array in extra_arrays.items():
                table = table.append_column(name, array.slice(offset, num_rows))
            table = table.filter(pa.array(keep_mask[offset:offset + num_rows]))
            offset += num_rows
            writer.write_table(table)
    tmp_path.rename(output_path)
