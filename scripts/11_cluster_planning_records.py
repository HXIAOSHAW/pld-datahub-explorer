"""
scripts/11_cluster_planning_records.py
----------------------------------------
Phase 3: Group multiple planning records that likely refer to the same
physical site into clusters.

Important: PLD centroid coordinate (49.766807, -7.55716) is a sentinel
null-coordinate value used when the LPA has not provided geometry. These
100 records are kept in the dataset but excluded from spatial clustering
(they cannot participate in proximity analysis).

Clustering approach (simple and transparent):
  1. Normalise site_name: strip whitespace, lowercase, collapse internal spaces
  2. Group records sharing the same normalised site_name within the same lpa_name
  3. For records without a usable site_name, group by rounded coordinates
     (4 d.p. ≈ 11m precision) + lpa_name
  4. Assign a human-readable cluster_id and cluster_name

Output: data/processed/pld_site_clusters.csv
"""

import logging
import re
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

# Sentinel coordinate used by PLD when geometry is absent
SENTINEL_LAT = 49.766807
SENTINEL_LON = -7.55716
SENTINEL_TOL = 0.001   # degrees


def is_sentinel(lat, lon) -> bool:
    try:
        return abs(float(lat) - SENTINEL_LAT) < SENTINEL_TOL and \
               abs(float(lon) - SENTINEL_LON) < SENTINEL_TOL
    except (TypeError, ValueError):
        return True


def normalise_site_name(name) -> str | None:
    if not name or (isinstance(name, float)):
        return None
    s = str(name).strip().lower()
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"[^\w\s]", "", s)
    return s if len(s) >= 4 else None


def safe_min_date(series: pd.Series) -> str:
    try:
        vals = pd.to_datetime(series.dropna(), dayfirst=True, errors="coerce").dropna()
        return vals.min().strftime("%Y-%m-%d") if not vals.empty else ""
    except Exception:
        return ""


def safe_max_date(series: pd.Series) -> str:
    try:
        vals = pd.to_datetime(series.dropna(), dayfirst=True, errors="coerce").dropna()
        return vals.max().strftime("%Y-%m-%d") if not vals.empty else ""
    except Exception:
        return ""


def is_recent(date_str: str) -> bool:
    if not date_str:
        return False
    try:
        return int(date_str[:4]) >= 2023
    except Exception:
        return False


def build_cluster_row(cluster_id: str, grp: pd.DataFrame) -> dict:
    # Pick representative record: highest relevance_score, then most recent
    grp_sorted = grp.sort_values(
        ["relevance_score", "valid_date"],
        ascending=[False, False],
        na_position="last",
    )
    rep = grp_sorted.iloc[0]

    # Centroid: mean of valid coordinates in group
    valid_coords = grp[~grp["_sentinel"]]
    if not valid_coords.empty:
        clat = valid_coords["centroid_lat"].mean()
        clon = valid_coords["centroid_lon"].mean()
    else:
        clat, clon = None, None

    cat_counts = {
        c: int((grp["signal_category"] == c).sum())
        for c in [
            "confirmed_data_centre", "likely_data_centre",
            "supporting_power_or_cooling", "telecoms_or_fibre",
            "generic_industrial", "server_room_or_it_upgrade",
            "noise_or_unclear",
        ]
    }

    earliest = safe_min_date(grp["valid_date"])
    latest_valid = safe_max_date(grp["valid_date"])
    latest_decision = safe_max_date(grp.get("decision_date", pd.Series(dtype=str)))
    active = is_recent(latest_valid) or is_recent(latest_decision)

    # Cluster confidence
    if cat_counts["confirmed_data_centre"] > 0:
        confidence = "High"
    elif cat_counts["likely_data_centre"] > 0 or cat_counts["supporting_power_or_cooling"] >= 2:
        confidence = "Medium"
    else:
        confidence = "Low"

    site_name = rep.get("site_name")
    if not site_name or (isinstance(site_name, float)):
        site_name = rep.get("lpa_name", "Unknown")

    return {
        "cluster_id": cluster_id,
        "cluster_name": str(site_name)[:100],
        "lpa_name": rep.get("lpa_name", ""),
        "representative_site_name": str(site_name)[:120],
        "representative_address": str(rep.get("site_address") or rep.get("street_name") or "")[:150],
        "centroid_lat": round(clat, 6) if clat is not None else None,
        "centroid_lon": round(clon, 6) if clon is not None else None,
        "has_valid_coordinates": clat is not None,
        "record_count": len(grp),
        "confirmed_data_centre_records": cat_counts["confirmed_data_centre"],
        "likely_data_centre_records": cat_counts["likely_data_centre"],
        "supporting_power_or_cooling_records": cat_counts["supporting_power_or_cooling"],
        "telecoms_or_fibre_records": cat_counts["telecoms_or_fibre"],
        "generic_industrial_records": cat_counts["generic_industrial"],
        "server_room_records": cat_counts["server_room_or_it_upgrade"],
        "noise_unclear_records": cat_counts["noise_or_unclear"],
        "earliest_valid_date": earliest,
        "latest_valid_date": latest_valid,
        "latest_decision_date": latest_decision,
        "active_or_recent_signal": active,
        "cluster_confidence": confidence,
        "source_record_ids": "|".join(str(i) for i in grp["id"].dropna()),
    }


def main() -> int:
    log.info("=== 11_cluster_planning_records.py: Site clustering ===")
    processed_dir = settings["paths"]["processed_dir"]

    validated = load_csv(processed_dir / "validated_signal_records.csv")
    if validated.empty:
        log.error("validated_signal_records.csv not found. Run Phase 2 first.")
        return 1

    log.info(f"Input: {len(validated)} validated records")

    # Tag sentinel coordinates
    validated["_sentinel"] = validated.apply(
        lambda r: is_sentinel(r.get("centroid_lat"), r.get("centroid_lon")), axis=1
    )
    sentinel_count = validated["_sentinel"].sum()
    log.info(f"Sentinel coordinates (excluded from spatial clustering): {sentinel_count}")

    # Normalise site name
    validated["_norm_site"] = validated["site_name"].apply(normalise_site_name)

    # Cluster key: normalised site_name + lpa_name (if site_name usable)
    # For records without a usable site name: rounded coords + lpa_name
    def cluster_key(row: pd.Series) -> str:
        lpa = str(row.get("lpa_name") or "unknown").strip().lower()
        if row["_norm_site"]:
            return f"site|{lpa}|{row['_norm_site']}"
        elif not row["_sentinel"]:
            lat_r = round(float(row["centroid_lat"]), 4)
            lon_r = round(float(row["centroid_lon"]), 4)
            return f"coord|{lpa}|{lat_r}|{lon_r}"
        else:
            # Sentinel + no site name — still group by lpa_name + description stub
            desc_stub = str(row.get("description") or "")[:40].lower().strip()
            return f"desc|{lpa}|{desc_stub}"

    validated["_cluster_key"] = validated.apply(cluster_key, axis=1)

    # Ensure relevance_score is numeric
    validated["relevance_score"] = pd.to_numeric(
        validated.get("relevance_score", 0), errors="coerce"
    ).fillna(0)

    cluster_rows: list[dict] = []
    cluster_seq = 1
    for key, grp in validated.groupby("_cluster_key"):
        cid = f"CLU{cluster_seq:04d}"
        cluster_rows.append(build_cluster_row(cid, grp))
        cluster_seq += 1

    clusters_df = pd.DataFrame(cluster_rows)

    # Sort by confidence then DC record count
    conf_order = {"High": 0, "Medium": 1, "Low": 2}
    clusters_df["_conf_sort"] = clusters_df["cluster_confidence"].map(conf_order).fillna(3)
    clusters_df = clusters_df.sort_values(
        ["_conf_sort", "confirmed_data_centre_records", "record_count"],
        ascending=[True, False, False],
    ).drop(columns=["_conf_sort"]).reset_index(drop=True)

    out = save_csv(clusters_df, processed_dir / "pld_site_clusters.csv")

    # Summary
    with_coords = clusters_df["has_valid_coordinates"].sum()
    high_clusters = len(clusters_df[clusters_df["cluster_confidence"] == "High"])
    med_clusters = len(clusters_df[clusters_df["cluster_confidence"] == "Medium"])

    print(f"\n--- Site Clustering Summary ---")
    print(f"  Input records   : {len(validated)}")
    print(f"  Sentinel records: {sentinel_count} (excluded from spatial clustering)")
    print(f"  Clusters created: {len(clusters_df)}")
    print(f"  With coordinates: {with_coords}")
    print(f"  High confidence : {high_clusters}")
    print(f"  Med confidence  : {med_clusters}")
    print(f"\n  Top clusters (by confirmed DC record count):")
    top = clusters_df[clusters_df["confirmed_data_centre_records"] > 0].head(10)
    for _, r in top.iterrows():
        print(f"    {r['cluster_id']} [{r['lpa_name']}] {r['cluster_name'][:55]:<55} "
              f"DC:{r['confirmed_data_centre_records']} total:{r['record_count']} "
              f"conf:{r['cluster_confidence']}")
    print(f"\n  Output: {out}")

    log.info(f"Clusters created: {len(clusters_df)}, with coords: {with_coords}")
    log.info("=== 11_cluster_planning_records.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
