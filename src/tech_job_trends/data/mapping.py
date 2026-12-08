import json
from pathlib import Path

import pandas as pd
import requests

from tech_job_trends.config import LEGACY_ID_PATH, MISSING_IT_CODES


URL = "https://taxonomy.api.jobtechdev.se/v1/taxonomy/graphql"
QUERY = """
query {
  concepts(type: "occupation-name", include_deprecated: true) {
    id preferred_label deprecated_legacy_id deprecated
    broader(type: "ssyk-level-4") {
      preferred_label
      broader(type: "occupation-field") { preferred_label }
    }
  }
}
"""


def get_legacy_id_data(out_path: Path) -> dict:
    """Occupation names with legacy ids from the JobTech taxonomy"""
    if out_path.exists():
        with out_path.open(encoding="utf-8") as f:
            return json.load(f)

    response = requests.get(URL, params={"query": QUERY}, timeout=60)
    response.raise_for_status()
    data = response.json()

    if "data" not in data:
        raise RuntimeError(data)

    with out_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return data


def get_mapping() -> pd.DataFrame:
    """Legacy occupation id -> occupation, occupation_group, occupation_field"""
    json_data = get_legacy_id_data(LEGACY_ID_PATH)

    rows = []
    for concept in json_data["data"]["concepts"]:
        legacy_id = concept["deprecated_legacy_id"]
        if not legacy_id:
            continue  # newer occupations have no legacy id

        group = concept["broader"][0] if concept["broader"] else {}
        field = group["broader"][0] if group.get("broader") else {}

        rows.append({
            "occupation_legacy_id": legacy_id,
            "occupation": concept["preferred_label"],
            "occupation_group": group.get("preferred_label"),
            "occupation_field": field.get("preferred_label"),
        })

    return pd.DataFrame(rows).set_index("occupation_legacy_id")


def get_field_map() -> dict[str, str]:
    mapping = get_mapping()
    return mapping["occupation_field"].to_dict() | {code: "Data/IT" for code in MISSING_IT_CODES}
