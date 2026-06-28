"""
scripts/05_analyse_results.py
------------------------------
Read all processed outputs and generate analysis summary tables.

Outputs:
  data/processed/top_relevant_records.csv
  data/processed/keyword_group_summary.csv
  data/processed/borough_summary.csv
  data/processed/orion_candidate_fields.csv
"""

import logging
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings, get_project_root
from src.io_utils import load_csv, save_csv, ensure_dir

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

ORION_FIELD_MAP = [
    # (field_name, use_case, notes)
    ("description", "Data centre signal", "Primary free-text field for keyword and NLP search"),
    ("lpa_name", "Planning activity context", "Borough-level geographic filtering"),
    ("borough", "Planning activity context", "Matches lpa_name in most cases"),
    ("application_type", "Planning risk context", "Filter full planning vs prior approval"),
    ("application_type_full", "Planning risk context", "More granular application classification"),
    ("development_type", "Industrial / utility context", "Categorised land use type"),
    ("decision", "Planning risk context", "Approved / refused / pending — planning risk signal"),
    ("status", "Planning risk context", "Current status of application"),
    ("site_name", "Data centre signal", "Named site — supports direct facility identification"),
    ("street_name", "Location mapping", "Street-level address for geocoding"),
    ("postcode", "Location mapping", "Postcode for geocoding and spatial joins"),
    ("valid_date", "Development pipeline", "Application submission date — pipeline timing signal"),
    ("decision_date", "Development pipeline", "Decision date — pipeline completion signal"),
    ("actual_commencement_date", "Development pipeline", "Construction start date"),
    ("actual_completion_date", "Development pipeline", "Construction completion date"),
    ("centroid_lat", "Location mapping", "WGS84 latitude for spatial analysis"),
    ("centroid_lon", "Location mapping", "WGS84 longitude for spatial analysis"),
    ("centroid_easting", "Location mapping", "BNG easting for OS-compatible spatial tools"),
    ("centroid_northing", "Location mapping", "BNG northing for OS-compatible spatial tools"),
    ("wgs84_polygon (raw)", "Location mapping", "Site boundary polygon — enables proximity and overlap analysis"),
    ("total_gia_gained", "Non-residential floorspace", "Gross internal area gained — floorspace growth signal"),
    ("lpa_app_no", "Planning activity context", "Reference number for LPA verification"),
    ("pp_id", "Planning activity context", "Planning Portal unique identifier"),
    ("url_planning_app", "Planning activity context", "Direct link to LPA planning record"),
    ("uprn", "Location mapping", "Unique Property Reference Number for address matching"),
    ("ward", "Planning activity context", "Sub-borough ward — more granular geographic signal"),
    ("appeal_status", "Planning risk context", "Whether application was appealed"),
    ("appeal_decision", "Planning risk context", "Appeal outcome — second-stage planning risk"),
    ("bo_system", "Data quality", "Back-office system used — affects data completeness"),
    ("last_updated", "Data quality", "Freshness indicator for the record"),
]


def make_keyword_group_summary(dc_df: pd.DataFrame) -> pd.DataFrame:
    """Summarise DC keyword results by matched_group_source."""
    if dc_df.empty:
        return pd.DataFrame()

    col = "matched_group_source" if "matched_group_source" in dc_df.columns else None

    if col:
        grp = dc_df.groupby(col)
    else:
        return pd.DataFrame()

    rows = []
    for name, subset in grp:
        row = {"group": name, "total_matches": len(subset)}
        if "relevance_label" in subset.columns:
            vc = subset["relevance_label"].value_counts()
            row["high_relevance_count"] = vc.get("High", 0)
            row["medium_relevance_count"] = vc.get("Medium", 0)
            row["low_relevance_count"] = vc.get("Low", 0)
        rows.append(row)
    return pd.DataFrame(rows)


def make_borough_summary(borough_df: pd.DataFrame, counts_df: pd.DataFrame) -> pd.DataFrame:
    if counts_df.empty:
        return pd.DataFrame()

    rows = []
    for _, r in counts_df.iterrows():
        borough = r["borough"]
        subset = (
            borough_df[borough_df["borough_queried"] == borough]
            if not borough_df.empty and "borough_queried" in borough_df.columns
            else pd.DataFrame()
        )
        high = len(subset[subset["relevance_label"] == "High"]) if not subset.empty and "relevance_label" in subset.columns else 0

        # Dominant signal type from matched_groups
        dominant = "N/A"
        if not subset.empty and "matched_groups" in subset.columns:
            all_groups = subset["matched_groups"].dropna().str.split("; ").explode()
            if not all_groups.empty:
                dominant = all_groups.value_counts().index[0]

        rows.append({
            "borough": borough,
            "total_matches": r.get("total_matches", 0),
            "high_relevance_count": high,
            "dominant_signal_type": dominant,
        })
    return pd.DataFrame(rows).sort_values("total_matches", ascending=False)


def main() -> int:
    log.info("=== 05_analyse_results.py: Analysis ===")
    processed_dir = settings["paths"]["processed_dir"]

    index_df = load_csv(processed_dir / "index_field_summary.csv")
    apps_df = load_csv(processed_dir / "applications_sample_flat.csv")
    dc_df = load_csv(processed_dir / "datacentre_keyword_results.csv")
    borough_df = load_csv(processed_dir / "borough_keyword_scan.csv")
    counts_df = load_csv(processed_dir / "borough_signal_counts.csv")

    log.info(f"Loaded: index={len(index_df)}, apps={len(apps_df)}, dc={len(dc_df)}, borough={len(borough_df)}, counts={len(counts_df)}")

    # 1. Top relevant records
    if not dc_df.empty and "relevance_score" in dc_df.columns:
        top_df = dc_df.sort_values("relevance_score", ascending=False).drop_duplicates("id")
        save_csv(top_df, processed_dir / "top_relevant_records.csv")
        log.info(f"top_relevant_records.csv: {len(top_df)} rows")
    else:
        top_df = pd.DataFrame()
        log.warning("dc_df empty or missing relevance_score — skipping top_relevant_records")

    # 2. Keyword group summary
    kw_summary = make_keyword_group_summary(dc_df)
    if not kw_summary.empty:
        save_csv(kw_summary, processed_dir / "keyword_group_summary.csv")
        log.info(f"keyword_group_summary.csv: {len(kw_summary)} rows")

    # 3. Borough summary
    borough_summary = make_borough_summary(borough_df, counts_df)
    if not borough_summary.empty:
        save_csv(borough_summary, processed_dir / "borough_summary.csv")
        log.info(f"borough_summary.csv: {len(borough_summary)} rows")

    # 4. Orion candidate fields
    fields_df = pd.DataFrame(ORION_FIELD_MAP, columns=["field", "use_case", "notes"])
    save_csv(fields_df, processed_dir / "orion_candidate_fields.csv")
    log.info(f"orion_candidate_fields.csv: {len(fields_df)} rows")

    # Print summary
    print(f"\n--- Analysis Summary ---")
    print(f"  top_relevant_records : {len(top_df)} records")
    print(f"  keyword_group_summary: {len(kw_summary)} groups")
    print(f"  borough_summary      : {len(borough_summary)} boroughs")
    print(f"  orion_candidate_fields: {len(fields_df)} fields mapped")

    if not top_df.empty and "relevance_label" in top_df.columns:
        print(f"\n  Relevance distribution:")
        for label, cnt in top_df["relevance_label"].value_counts().items():
            print(f"    {label:<8}: {cnt}")

    log.info("=== 05_analyse_results.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
