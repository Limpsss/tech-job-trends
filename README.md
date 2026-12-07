# Tech job trends in Swedish job ads 2006–2026

TDDE16 project: how has the language of Swedish tech job ads changed over 20 years?

- **RQ1:** Can tech ads be identified from text alone, and how well does a classifier trained on early years hold up over time?
- **RQ2:** What changed? Topics and terms (AI, cloud, remote, security, …) in tech ads over time.

Tech/non-tech labels come from the ads occupation codes.

## Setup

```
uv sync
```

Download the JobTech historical job ads (regular, not the enriched ones in `berikade/`) from <https://data.jobtechdev.se/annonser/historiska/index.html>. Unzip the `YYYY.jsonl.zip` files into `data/raw/`, one `.jsonl` file per year (`2006.jsonl` … `2026-Q3.jsonl`). The `*_municipality_patched` files are not needed.

## Build the dataset

```
uv run python -m tech_job_trends.process_data
```

Each step skips files that already exist, so the script can be stopped and rerun.

| Step | Output | What it does |
|---|---|---|
| Process | `data/processed/` | Raw JSON → parquet, keeps the needed fields |
| Clean | `data/clean/` | Drops empty ads and duplicate descriptions |
| Sample | `data/sample/` | All Data/IT ads + equally many random other ads, per year |
| Merge | `data/dataset.parquet` | All samples in one file (~1M ads) |

The occupation taxonomy is downloaded to `data/legacy_id.json` on the first run.

See [DATA.md](DATA.md) for per-year statistics and a description of `dataset.parquet`.

## Code

- `src/tech_job_trends/` – pipeline (`process_data`, `cleaning`, `mapping`, `sampling`) and settings (`config.py`)
- `notebooks/` – exploration
