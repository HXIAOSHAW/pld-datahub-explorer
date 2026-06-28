"""
scripts/03_search_datacentre_signals.py
----------------------------------------
Search the applications index for data centre and infrastructure signals.
Runs one query per keyword group from config/keywords.yaml.
Deduplicates results by id.
Applies relevance scoring from src.scoring.
"""

import logging
import sys
from pathlib import Path

import pandas as pd
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings, get_project_root, load_keywords
from src.pld_client import PLDClient
from src.flatten import hits_from_response, total_from_response, flatten_hits
from src.scoring import score_records, build_group_query_string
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


def main() -> int:
    log.info("=== 03_search_datacentre_signals.py: DC signal search ===")
    client = PLDClient()
    raw_dir = settings["paths"]["raw_dir"]
    processed_dir = settings["paths"]["processed_dir"]
    max_results = settings["api"]["max_results"]

    kw_cfg = load_keywords()
    if not kw_cfg:
        log.error("keywords.yaml is empty or missing.")
        return 1

    all_raw: dict = {}
    all_rows: list[dict] = []
    seen_ids: set[str] = set()

    for group_name in tqdm(list(kw_cfg.keys()), desc="Keyword groups"):
        qs = build_group_query_string(group_name)
        if not qs:
            log.warning(f"No query string for group: {group_name}")
            continue

        body = {
            "size": max_results,
            "query": {"query_string": {"query": qs}},
        }

        result = client.search("applications", body)
        if result is None:
            log.warning(f"No result for group: {group_name}")
            all_raw[group_name] = {"error": "no_response"}
            continue

        all_raw[group_name] = result
        hits = hits_from_response(result)
        total = total_from_response(result)
        new_count = 0

        for row in flatten_hits(hits):
            rid = row.get("id") or ""
            if rid not in seen_ids:
                seen_ids.add(rid)
                row["matched_group_source"] = group_name
                all_rows.append(row)
                new_count += 1

        log.info(f"  {group_name:<30} total={total}  retrieved={len(hits)}  new_unique={new_count}")

    # Save raw
    save_json(all_raw, raw_dir / "datacentre_keyword_results.json")

    if not all_rows:
        log.warning("No records found across all keyword groups.")
        return 1

    # Score
    scored = score_records(all_rows)
    df = pd.DataFrame(scored)
    out = save_csv(df, processed_dir / "datacentre_keyword_results.csv")

    print(f"\n--- DC Signal Search Summary ---")
    print(f"  Groups searched  : {len(kw_cfg)}")
    print(f"  Unique records   : {len(df)}")
    if "relevance_label" in df.columns:
        for label, cnt in df["relevance_label"].value_counts().items():
            print(f"    {label:<8} : {cnt}")
    print(f"  Output: {out}")
    log.info("=== 03_search_datacentre_signals.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
