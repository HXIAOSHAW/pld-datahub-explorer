"""
scripts/02_sample_applications.py
-----------------------------------
Pull a small sample from the applications index.
Uses the 'sample_applications' query template if available.
Saves raw JSON and a flattened CSV.
"""

import logging
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings, get_project_root, get_query_template
from src.pld_client import PLDClient
from src.flatten import hits_from_response, total_from_response, flatten_hits
from src.io_utils import save_json, save_csv, ensure_dir

root = get_project_root()
ensure_dir(root / "logs")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(root / "logs" / "pld_api_explorer.log"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)

EXPECTED_FIELDS = [
    "id", "lpa_name", "lpa_app_no", "application_type", "description",
    "site_name", "street_name", "postcode", "valid_date", "decision_date",
    "decision", "status", "centroid_lat", "centroid_lon",
]


def main() -> int:
    log.info("=== 02_sample_applications.py: Sample applications ===")
    client = PLDClient()
    raw_dir = settings["paths"]["raw_dir"]
    processed_dir = settings["paths"]["processed_dir"]

    # Use template if available, else fall back to simple match_all
    tmpl = get_query_template("sample_applications")
    body = tmpl["body"] if tmpl and "body" in tmpl else {"size": 20, "query": {"match_all": {}}}

    result = client.search("applications", body)
    if result is None:
        log.error("Failed to retrieve applications sample.")
        return 1

    save_json(result, raw_dir / "applications_sample.json")

    hits = hits_from_response(result)
    total = total_from_response(result)
    log.info(f"Total in index: {total} | Sample retrieved: {len(hits)}")

    if not hits:
        log.warning("No hits returned.")
        return 1

    rows = flatten_hits(hits)
    df = pd.DataFrame(rows)
    out = save_csv(df, processed_dir / "applications_sample_flat.csv")

    # Report field coverage
    present = [f for f in EXPECTED_FIELDS if f in df.columns and df[f].notna().any()]
    missing = [f for f in EXPECTED_FIELDS if f not in df.columns]

    print(f"\n--- Applications Sample ---")
    print(f"  Total in index : {total}")
    print(f"  Records fetched: {len(hits)}")
    print(f"  CSV columns    : {len(df.columns)}")
    print(f"  Expected fields present : {', '.join(present)}")
    if missing:
        print(f"  Fields not found in CSV : {', '.join(missing)}")
    print(f"  Output: {out}")
    log.info("=== 02_sample_applications.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
