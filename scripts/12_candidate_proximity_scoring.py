"""
scripts/12_candidate_proximity_scoring.py
------------------------------------------
Phase 3: For each candidate site, score nearby planning intelligence
using haversine distances to site clusters and individual records.

Distance bands: 1 km, 3 km, 5 km, 10 km

Planning intelligence score (capped at 100):
  +30  confirmed DC cluster within 3km
  +20  confirmed DC cluster within 5km  (if not already +30)
  +10  confirmed DC cluster within 10km (if not already +20/+30)
  +15  supporting power/cooling records within 3km
  +10  telecoms/fibre records within 3km
  +10  active/recent clusters within 5km
  +5   industrial/utility records within 3km

Score label:
  75-100 : Very strong planning intelligence signal
  50-74  : Strong planning intelligence signal
  25-49  : Moderate planning intelligence signal
  1-24   : Weak planning intelligence signal
  0      : No nearby signal

IMPORTANT: This score measures planning/development context density.
It is NOT a site feasibility score.

Outputs:
  data/processed/candidate_proximity_results.csv  (one row per candidate×cluster pair)
  data/processed/candidate_site_scores.csv        (one row per candidate)
"""

import logging
import math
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

SENTINEL_LAT = 49.766807
SENTINEL_TOL = 0.001

BANDS_KM = [1, 3, 5, 10]


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in kilometres."""
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def score_label(score: int) -> str:
    if score >= 75:
        return "Very strong planning intelligence signal"
    if score >= 50:
        return "Strong planning intelligence signal"
    if score >= 25:
        return "Moderate planning intelligence signal"
    if score >= 1:
        return "Weak planning intelligence signal"
    return "No nearby signal"


def load_candidates(path: Path) -> pd.DataFrame:
    df = load_csv(path)
    if df.empty:
        log.error(f"candidate_sites.csv not found or empty: {path}")
        return df
    # Fill lat/lon from postcode placeholder (future geocoding hook)
    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
    valid = df[df["latitude"].notna() & df["longitude"].notna()]
    log.info(f"Candidates loaded: {len(valid)} with coordinates (of {len(df)} total)")
    return valid


def compute_proximity(candidate: pd.Series, clusters: pd.DataFrame, records: pd.DataFrame) -> dict:
    clat, clon = float(candidate["latitude"]), float(candidate["longitude"])
    cid = str(candidate["candidate_id"])

    # Filter clusters with valid coords
    spatial_clusters = clusters[
        clusters["has_valid_coordinates"] == True  # noqa: E712
    ].copy()

    # Compute distances to all spatial clusters
    spatial_clusters["_dist_km"] = spatial_clusters.apply(
        lambda r: haversine(clat, clon, float(r["centroid_lat"]), float(r["centroid_lon"])),
        axis=1,
    )

    # Filter records with valid coords (non-sentinel)
    valid_records = records[
        records["centroid_lat"].notna() &
        (abs(records["centroid_lat"] - SENTINEL_LAT) > SENTINEL_TOL)
    ].copy()
    valid_records["_dist_km"] = valid_records.apply(
        lambda r: haversine(clat, clon, float(r["centroid_lat"]), float(r["centroid_lon"])),
        axis=1,
    )

    # ── Cluster-level metrics ──────────────────────────────────────────────
    dc_clusters = spatial_clusters[spatial_clusters["confirmed_data_centre_records"] > 0]

    nearest_dc = dc_clusters.nsmallest(1, "_dist_km") if not dc_clusters.empty else pd.DataFrame()
    nearest_dc_name = nearest_dc.iloc[0]["cluster_name"] if not nearest_dc.empty else "None"
    nearest_dc_dist = round(nearest_dc.iloc[0]["_dist_km"], 2) if not nearest_dc.empty else None

    def dc_count_within(km: float) -> int:
        return int((dc_clusters["_dist_km"] <= km).sum())

    def active_clusters_within(km: float) -> int:
        active = spatial_clusters[
            (spatial_clusters["active_or_recent_signal"] == True) &  # noqa: E712
            (spatial_clusters["cluster_confidence"].isin(["High", "Medium"]))
        ]
        return int((active["_dist_km"] <= km).sum())

    # ── Record-level metrics ───────────────────────────────────────────────
    def rec_count_within(km: float, categories: list[str]) -> int:
        return int(valid_records[
            valid_records["signal_category"].isin(categories) &
            (valid_records["_dist_km"] <= km)
        ].shape[0])

    power_3km = rec_count_within(3, ["supporting_power_or_cooling"])
    telecoms_3km = rec_count_within(3, ["telecoms_or_fibre"])
    industrial_3km = rec_count_within(3, ["generic_industrial", "industrial_utility_context"])
    total_3km = int((valid_records["_dist_km"] <= 3).sum())
    total_5km = int((valid_records["_dist_km"] <= 5).sum())

    # ── Planning intelligence score ────────────────────────────────────────
    score = 0
    score_breakdown: list[str] = []

    dc_1km = dc_count_within(1)
    dc_3km = dc_count_within(3)
    dc_5km = dc_count_within(5)
    dc_10km = dc_count_within(10)

    if dc_3km > 0:
        score += 30
        score_breakdown.append(f"+30 confirmed DC cluster within 3km ({dc_3km})")
    elif dc_5km > 0:
        score += 20
        score_breakdown.append(f"+20 confirmed DC cluster within 5km ({dc_5km})")
    elif dc_10km > 0:
        score += 10
        score_breakdown.append(f"+10 confirmed DC cluster within 10km ({dc_10km})")

    if power_3km > 0:
        score += 15
        score_breakdown.append(f"+15 power/cooling within 3km ({power_3km})")

    if telecoms_3km > 0:
        score += 10
        score_breakdown.append(f"+10 telecoms/fibre within 3km ({telecoms_3km})")

    active_5km = active_clusters_within(5)
    if active_5km > 0:
        score += 10
        score_breakdown.append(f"+10 active clusters within 5km ({active_5km})")

    if industrial_3km > 0:
        score += 5
        score_breakdown.append(f"+5 industrial/utility within 3km ({industrial_3km})")

    score = min(score, 100)

    return {
        "candidate_id": cid,
        "candidate_name": candidate.get("candidate_name", cid),
        "candidate_lat": clat,
        "candidate_lon": clon,
        "nearest_confirmed_dc_cluster": nearest_dc_name,
        "nearest_confirmed_dc_distance_km": nearest_dc_dist,
        "confirmed_dc_clusters_within_1km": dc_1km,
        "confirmed_dc_clusters_within_3km": dc_3km,
        "confirmed_dc_clusters_within_5km": dc_5km,
        "confirmed_dc_clusters_within_10km": dc_10km,
        "supporting_power_or_cooling_records_within_3km": power_3km,
        "telecoms_or_fibre_records_within_3km": telecoms_3km,
        "industrial_or_utility_records_within_3km": industrial_3km,
        "active_or_recent_clusters_within_5km": active_5km,
        "total_planning_signal_records_within_3km": total_3km,
        "total_planning_signal_records_within_5km": total_5km,
        "planning_intelligence_score": score,
        "score_label": score_label(score),
        "score_breakdown": "; ".join(score_breakdown) if score_breakdown else "No nearby signals",
        "notes": candidate.get("notes", ""),
    }


def build_proximity_detail_rows(
    candidate: pd.Series, clusters: pd.DataFrame
) -> list[dict]:
    """One row per (candidate, nearby cluster within 10km) for the detail CSV."""
    clat, clon = float(candidate["latitude"]), float(candidate["longitude"])
    cid = str(candidate["candidate_id"])

    spatial = clusters[clusters["has_valid_coordinates"] == True].copy()  # noqa: E712
    spatial["_dist_km"] = spatial.apply(
        lambda r: haversine(clat, clon, float(r["centroid_lat"]), float(r["centroid_lon"])),
        axis=1,
    )
    nearby = spatial[spatial["_dist_km"] <= 10].sort_values("_dist_km")

    rows = []
    for _, cl in nearby.iterrows():
        rows.append({
            "candidate_id": cid,
            "candidate_name": candidate.get("candidate_name", cid),
            "cluster_id": cl["cluster_id"],
            "cluster_name": cl["cluster_name"],
            "lpa_name": cl["lpa_name"],
            "distance_km": round(cl["_dist_km"], 3),
            "cluster_confidence": cl["cluster_confidence"],
            "confirmed_dc_records": cl["confirmed_data_centre_records"],
            "likely_dc_records": cl["likely_data_centre_records"],
            "power_cooling_records": cl["supporting_power_or_cooling_records"],
            "record_count": cl["record_count"],
            "active_or_recent": cl["active_or_recent_signal"],
            "latest_valid_date": cl["latest_valid_date"],
            "centroid_lat": cl["centroid_lat"],
            "centroid_lon": cl["centroid_lon"],
        })
    return rows


def main() -> int:
    log.info("=== 12_candidate_proximity_scoring.py: Proximity scoring ===")
    processed_dir = settings["paths"]["processed_dir"]
    input_dir = root / "data" / "input"

    candidates = load_candidates(input_dir / "candidate_sites.csv")
    if candidates.empty:
        return 1

    clusters = load_csv(processed_dir / "pld_site_clusters.csv")
    records = load_csv(processed_dir / "validated_signal_records.csv")

    if clusters.empty:
        log.error("pld_site_clusters.csv not found. Run script 11 first.")
        return 1

    log.info(f"Clusters: {len(clusters)}, Records: {len(records)}, Candidates: {len(candidates)}")

    score_rows: list[dict] = []
    detail_rows: list[dict] = []

    for _, candidate in candidates.iterrows():
        log.info(f"Scoring: {candidate['candidate_id']} — {candidate['candidate_name']}")
        score_row = compute_proximity(candidate, clusters, records)
        score_rows.append(score_row)
        detail_rows.extend(build_proximity_detail_rows(candidate, clusters))

    scores_df = pd.DataFrame(score_rows)
    detail_df = pd.DataFrame(detail_rows)

    scores_out = save_csv(scores_df, processed_dir / "candidate_site_scores.csv")
    detail_out = save_csv(detail_df, processed_dir / "candidate_proximity_results.csv")

    print(f"\n--- Candidate Proximity Scoring ---")
    print(f"  Candidates scored : {len(scores_df)}")
    print(f"  Detail rows       : {len(detail_df)}")
    print()
    for _, r in scores_df.sort_values("planning_intelligence_score", ascending=False).iterrows():
        print(f"  {r['candidate_id']}  {r['candidate_name'][:40]:<40}  "
              f"Score={r['planning_intelligence_score']:>3}  {r['score_label']}")
        print(f"    Nearest DC: {r['nearest_confirmed_dc_cluster'][:60]} "
              f"({r['nearest_confirmed_dc_distance_km']} km)")
        print(f"    Breakdown : {r['score_breakdown']}")
        print()

    print(f"  Scores  : {scores_out}")
    print(f"  Detail  : {detail_out}")
    log.info("=== 12_candidate_proximity_scoring.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
