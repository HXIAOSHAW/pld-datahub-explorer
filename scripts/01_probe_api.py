"""
scripts/01_probe_api.py
------------------------
Test API connectivity for each available index.
Saves one raw JSON response per index to data/raw/.
Extracts top-level _source fields and saves summary to
data/processed/index_field_summary.csv.
"""

import logging
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings, get_project_root
from src.pld_client import PLDClient
from src.flatten import hits_from_response, total_from_response
from src.io_utils import save_json, save_csv, ensure_dir

# Configure logging to file + console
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


def main() -> int:
    log.info("=== 01_probe_api.py: Index probe ===")
    client = PLDClient()
    indices = settings["api"]["indices"]
    raw_dir = settings["paths"]["raw_dir"]
    processed_dir = settings["paths"]["processed_dir"]

    rows: list[dict] = []

    for index in indices:
        log.info(f"Probing: {index}")
        result = client.probe_index(index)

        if result is None:
            log.warning(f"  FAILED: {index}")
            rows.append({
                "index": index,
                "reachable": False,
                "hit_count_sample": None,
                "fields_found": "",
                "error_message": "no response or HTTP error",
            })
            continue

        # Save raw response
        save_json(result, raw_dir / f"index_probe_{index.replace('-', '_')}.json")

        # Extract fields
        hits = hits_from_response(result)
        total = total_from_response(result)
        fields: list[str] = []
        if hits:
            src = hits[0].get("_source", {})
            if isinstance(src, dict):
                fields = list(src.keys())

        log.info(f"  OK  | total={total} | fields={len(fields)}")
        rows.append({
            "index": index,
            "reachable": True,
            "hit_count_sample": total,
            "fields_found": ", ".join(fields),
            "error_message": "",
        })

    df = pd.DataFrame(rows)
    out = save_csv(df, processed_dir / "index_field_summary.csv")

    print("\n--- Index Probe Summary ---")
    for _, r in df.iterrows():
        status = "OK    " if r["reachable"] else "FAILED"
        print(f"  {r['index']:<48} {status} hits={r['hit_count_sample']}")
    print(f"\n  Summary CSV: {out}")
    log.info("=== 01_probe_api.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
