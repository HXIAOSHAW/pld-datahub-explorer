"""
scripts/04_borough_keyword_scan.py
------------------------------------
Run keyword scans by London borough.
For each borough, queries with a bool filter on lpa_name + all keyword groups.
Applies scoring. Saves per-record CSV and signal count summary.
"""

import logging
import sys
from pathlib import Path

import pandas as pd
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings, get_project_root, load_boroughs, load_keywords
from src.pld_client import PLDClient
from src.flatten import hits_from_response, total_from_response, flatten_hits
from src.scoring import score_records, build_combined_query_string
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


def build_borough_body(borough: str, qs: str, max_results: int) -> dict:
    return {
        "size": max_results,
        "query": {
            "bool": {
                "must": [{"query_string": {"query": qs}}],
                "filter": [{
                    "bool": {
                        "should": [
                            {"term": {"lpa_name.raw": borough}},
                            {"term": {"lpa_name.keyword": borough}},
                            {"match": {"lpa_name": borough}},
                        ],
                        "minimum_should_match": 1,
                    }
                }],
            }
        },
    }


def main() -> int:
    log.info("=== 04_borough_keyword_scan.py: Borough keyword scan ===")
    client = PLDClient()
    raw_dir = settings["paths"]["raw_dir"]
    processed_dir = settings["paths"]["processed_dir"]
    max_results = settings["api"]["max_results"]

    boroughs = load_boroughs()
    kw_cfg = load_keywords()
    qs = build_combined_query_string()
    group_names = list(kw_cfg.keys())

    all_raw: dict = {}
    all_rows: list[dict] = []
    signal_counts: list[dict] = []

    for borough in tqdm(boroughs, desc="Boroughs"):
        body = build_borough_body(borough, qs, max_results)
        result = client.search("applications", body)

        if result is None:
            log.warning(f"No result for: {borough}")
            all_raw[borough] = {"error": "no_response"}
            signal_counts.append({"borough": borough, "total_matches": 0, "status": "FAILED"})
            continue

        all_raw[borough] = result
        hits = hits_from_response(result)
        total = total_from_response(result)

        rows = flatten_hits(hits)
        scored = score_records(rows)
        for r in scored:
            r["borough_queried"] = borough
        all_rows.extend(scored)

        log.info(f"  {borough:<28} total={total}  retrieved={len(hits)}")
        signal_counts.append({
            "borough": borough,
            "total_matches": total,
            "retrieved": len(hits),
            "status": "OK",
        })

    # Save raw
    save_json(all_raw, raw_dir / "borough_keyword_scan.json")

    if all_rows:
        df = pd.DataFrame(all_rows)
        save_csv(df, processed_dir / "borough_keyword_scan.csv")
    else:
        df = pd.DataFrame()
        log.warning("No records found.")

    # Build signal counts with group breakdown
    counts_rows: list[dict] = []
    for sc in signal_counts:
        borough = sc["borough"]
        subset = df[df["borough_queried"] == borough] if not df.empty else pd.DataFrame()
        row: dict = {
            "borough": borough,
            "total_matches": sc["total_matches"],
            "high_relevance_count": len(subset[subset["relevance_label"] == "High"]) if not subset.empty and "relevance_label" in subset.columns else 0,
            "medium_relevance_count": len(subset[subset["relevance_label"] == "Medium"]) if not subset.empty and "relevance_label" in subset.columns else 0,
            "low_relevance_count": len(subset[subset["relevance_label"] == "Low"]) if not subset.empty and "relevance_label" in subset.columns else 0,
        }
        # Count by keyword group (via matched_groups)
        for gname in group_names:
            if not subset.empty and "matched_groups" in subset.columns:
                row[f"{gname}_count"] = subset["matched_groups"].str.contains(gname, na=False).sum()
            else:
                row[f"{gname}_count"] = 0
        counts_rows.append(row)

    counts_df = pd.DataFrame(counts_rows).sort_values("total_matches", ascending=False)
    save_csv(counts_df, processed_dir / "borough_signal_counts.csv")

    print(f"\n--- Borough Keyword Scan Summary ---")
    for _, r in counts_df.iterrows():
        bar = "#" * min(int(r["total_matches"] / 100), 30)
        print(f"  {r['borough']:<28} {r['total_matches']:>5}  {bar}")
    print(f"\n  Total records  : {len(all_rows)}")
    print(f"  Counts CSV     : {processed_dir / 'borough_signal_counts.csv'}")
    log.info("=== 04_borough_keyword_scan.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
