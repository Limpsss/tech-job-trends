from pathlib import Path

import pyarrow as pa

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"  # all ads, one parquet per raw file
CLEAN = DATA / "clean"  # empty ads removed + deduplicated, one parquet per raw file
SAMPLE = DATA / "sample"  # all Data/IT ads + equally many random other ads, per raw file
DATASET = DATA / "dataset.parquet"  # all sample files merged into one
GENERATED = ROOT / "generated" # generated model experiment results
BATCH_SIZE = 50000
SEED = 42
TECH_FIELD = "Data/IT"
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

# Made by claude-code:
# Legacy occupation codes found in pre-2020 ads but missing from the JobTech taxonomy,
# labelled by hand from their ad headlines. Ad counts are deduplicated ads in 2006–2019.
MISSING_IT_CODES = {
    # clearly IT: most headlines are IT roles
    "2409",  # 10,351  systemutvecklare, .NET/C#, SharePoint (2007–2013)
    "5897",  #  2,033  webb-/Java-/.NET-utvecklare (2007–2008)
    "5895",  #  1,222  IT-arkitekt, mjukvarudesigner, systemutvecklare
    "2522",  #    895  systemtekniker, supporttekniker, systemadministratör
    "2417",  #    865  systemtekniker, Linux systems administrator
    "5612",  #    636  helpdesktekniker
    "2420",  #    221  webbutvecklare, webbmaster
    "3100",  #    199  systemadministratör, IT-administratör, system specialist
    "6895",  #    171  supporttekniker, helpdesk, IT-support
    "2432",  #    157  programmerare, Java/embedded
    "2430",  #    150  .NET/C++ utvecklare, SW designer
    "826",   #    144  PC-tekniker, IT-tekniker
    "2428",  #    140  programmerare, Javautvecklare
    "5360",  #    125  webbadministratör, webbprogrammerare
    "2408",  #    123  utvecklare (inbyggda system, Linux, C#), testare
    "5311",  #    117  applikationsutvecklare, .NET-utvecklare
    "2412",  #     93  systemarkitekt, IT-arkitekt
    "823",   #     37  datatekniker, IT-tekniker
    "2431",  #     31  mjukvaruutvecklare, programvarukonstruktör
    "2418",  #      5  systemutvecklare, applikationsutvecklare
    # probable IT: mixed, but the main roles are Data/IT in today's taxonomy
    "2914",  #    581  systemanalytiker, kravanalytiker, BI, testare (some business analysts)
    "2543",  #    180  IT-ansvarig, IT-samordnare, IT-support, teknisk projektledare
    "2920",  #     14  configuration/incident manager, systemtestare
    "2407",  #     17  databasanalytiker, support engineer, SharePoint-admin
    "6530",  #      5  interaktionsdesigner
}