"""
scripts/15_candidate_proximity_scoring_v2.py
---------------------------------------------
Phase 4: Distance-weighted planning intelligence scoring v2.

v2 improvements over Phase 3:
- Eliminates binary yes/no bands in favour of a distance-graduated nearest-DC score
- Awards density points per cluster within each band (not capped by binary presence)
- Each component has its own cap to prevent single-factor domination
- Score 85-100 is now reserved for genuinely exceptional sites (multiple DC clusters
  within 1km + strong supporting infrastructure)

Phase 4.1 fixes:
- Template files are NEVER used as live private input
- Private mode only activates when data/private/orion_candidate_sites.csv exists
- Coverage warning logic uses structured status fields; no false warnings for London candidates

Private candidate input resolution (strict two-path):
  A. data/private/orion_candidate_sites.csv  →  private mode  (private_orion_candidates_used=True)
  B. data/input/candidate_sites.csv          →  test mode     (private_orion_candidates_used=False)
  data/private/orion_candidate_sites.template.csv is documentation only — never loaded as input.

Outputs (always produced):
  data/processed/candidate_site_scores_v2_internal.csv
  data/processed/candidate_proximity_results_v2_internal.csv
  data/processed/candidate_site_scores_v2_sanitised.csv
  data/processed/candidate_proximity_results_v2_sanitised.csv
"""

import logging
import math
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

SENTINEL_LAT = 49.766807
SENTINEL_TOL = 0.001

# ── Scoring parameters (v2) ───────────────────────────────────────────────────

# A. Nearest confirmed DC distance
DC_DIST_SCORE = [
    (1.0,  25),
    (3.0,  18),
    (5.0,  10),
    (10.0,  5),
]  # (max_km, points) in descending-priority order

# B. DC density per band (per cluster, each band independently capped)
DC_DENSITY_1KM_PER  = 4;   DC_DENSITY_1KM_CAP  = 20
DC_DENSITY_3KM_PER  = 2;   DC_DENSITY_3KM_CAP  = 20
DC_DENSITY_5KM_PER  = 1;   DC_DENSITY_5KM_CAP  = 10

# C–F. Supporting signal caps
POWER_COOLING_PER = 2;  POWER_COOLING_CAP   = 15
TELECOMS_PER      = 2;  TELECOMS_CAP        = 10
ACTIVE_PER        = 2;  ACTIVE_CAP          = 15
INDUSTRIAL_PER    = 1;  INDUSTRIAL_CAP      = 10

TOTAL_CAP = 100

LABELS = [
    (85, "Very strong planning intelligence signal"),
    (65, "Strong planning intelligence signal"),
    (40, "Moderate planning intelligence signal"),
    (15, "Weak planning intelligence signal"),
    (0,  "Minimal or no PLD planning signal"),
]

# Sanitised letter labels
ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# ── Helpers ───────────────────────────────────────────────────────────────────

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def score_label(score: int) -> str:
    for threshold, label in LABELS:
        if score >= threshold:
            return label
    return "Minimal or no PLD planning signal"


# Approximate Greater London bounding box
LONDON_LAT_MIN, LONDON_LAT_MAX = 51.28, 51.70
LONDON_LON_MIN, LONDON_LON_MAX = -0.55, 0.35


def resolve_input(private_dir: Path, input_dir: Path) -> tuple[pd.DataFrame, str, bool]:
    """
    Strict two-path input resolution.
    Returns (df, source_label, private_orion_candidates_used).

    ONLY data/private/orion_candidate_sites.csv triggers private mode.
    The .template.csv is documentation only and is NEVER loaded as input.
    """
    private_real = private_dir / "orion_candidate_sites.csv"
    public       = input_dir   / "candidate_sites.csv"

    if private_real.exists():
        df = pd.read_csv(private_real)
        df["latitude"]  = pd.to_numeric(df.get("latitude",  pd.Series(dtype=float)), errors="coerce")
        df["longitude"] = pd.to_numeric(df.get("longitude", pd.Series(dtype=float)), errors="coerce")
        valid = df[df["latitude"].notna() & df["longitude"].notna()]
        if not valid.empty:
            print("\n  Using private Orion candidate input: data/private/orion_candidate_sites.csv")
            log.info(f"Candidate input: data/private/orion_candidate_sites.csv ({len(valid)} rows) [PRIVATE]")
            return valid.copy(), "data/private/orion_candidate_sites.csv", True
        log.warning("data/private/orion_candidate_sites.csv exists but has no usable coordinates — falling back.")

    if public.exists():
        df = pd.read_csv(public)
        df["latitude"]  = pd.to_numeric(df.get("latitude",  pd.Series(dtype=float)), errors="coerce")
        df["longitude"] = pd.to_numeric(df.get("longitude", pd.Series(dtype=float)), errors="coerce")
        valid = df[df["latitude"].notna() & df["longitude"].notna()]
        if not valid.empty:
            print("\n  No private Orion candidate input found. Using test candidates: data/input/candidate_sites.csv")
            log.info(f"Candidate input: data/input/candidate_sites.csv ({len(valid)} rows) [TEST]")
            return valid.copy(), "data/input/candidate_sites.csv", False

    log.error("No usable candidate input found.")
    return pd.DataFrame(), "", False


def validate_candidate_input(df: pd.DataFrame, private_mode: bool) -> None:
    """Validate candidate DataFrame. Raises ValueError on fatal problems; logs warnings."""
    if df.empty:
        raise ValueError("Candidate input is empty.")

    required_id = "internal_candidate_id" if private_mode else "candidate_id"
    if required_id not in df.columns:
        log.warning(f"Expected ID column '{required_id}' not found — will use fallback.")

    for col in ["latitude", "longitude"]:
        if col not in df.columns:
            raise ValueError(f"Required column '{col}' missing from candidate input.")
        if df[col].isna().all():
            raise ValueError(f"All values in '{col}' are missing. Cannot proceed without coordinates.")
        missing = df[col].isna().sum()
        if missing:
            log.warning(f"{missing} row(s) have missing '{col}' and will be skipped.")

    if "postcode" in df.columns:
        no_coord = df[df["postcode"].notna() & (df["latitude"].isna() | df["longitude"].isna())]
        if not no_coord.empty:
            log.warning(
                f"{len(no_coord)} row(s) have postcode but no coordinates — "
                "geocoding is not implemented; these rows will be skipped."
            )


def compute_coverage_status(
    lat: float,
    lon: float,
    nearest_any_dist: float | None,
    clusters_10km: int,
) -> tuple[str, str]:
    """
    Return (pld_coverage_status, pld_coverage_warning).

    A. No nearby cluster at all        → outside_pld_coverage
    B. Nearest cluster > 15 km         → outside_or_far_from_pld_coverage
    C. clusters_within_10km = 0        → weak_nearby_pld_context
    D. Outside London bbox, near PLD   → near_pld_edge
    E. Normal London with clusters     → within_pld_analysis_context  (no warning)
    """
    if nearest_any_dist is None:
        return (
            "outside_pld_coverage",
            "No nearby PLD planning clusters found. "
            "Candidate may be outside PLD coverage. "
            "Weak PLD signal does not indicate weak site feasibility.",
        )

    if nearest_any_dist > 15.0:
        return (
            "outside_or_far_from_pld_coverage",
            f"Nearest PLD planning cluster is {nearest_any_dist:.1f} km away (>15 km). "
            "Weak PLD signal should not be interpreted as weak site feasibility.",
        )

    if clusters_10km == 0:
        return (
            "weak_nearby_pld_context",
            "No PLD planning clusters within 10 km. "
            "Candidate may be near the edge of PLD coverage.",
        )

    outside_london = not (
        LONDON_LAT_MIN <= lat <= LONDON_LAT_MAX and
        LONDON_LON_MIN <= lon <= LONDON_LON_MAX
    )
    if outside_london:
        return (
            "near_pld_edge",
            "Candidate appears outside the approximate Greater London core area "
            "but near PLD records. Interpret PLD signal as edge-context only.",
        )

    return ("within_pld_analysis_context", "")


def compute_score_v2(
    candidate: pd.Series,
    clusters: pd.DataFrame,
    records: pd.DataFrame,
) -> dict:
    clat = float(candidate["latitude"])
    clon = float(candidate["longitude"])

    spatial = clusters[clusters["has_valid_coordinates"] == True].copy()  # noqa: E712
    spatial["_dist"] = spatial.apply(
        lambda r: haversine(clat, clon, float(r["centroid_lat"]), float(r["centroid_lon"])),
        axis=1,
    )

    valid_rec = records[
        records["centroid_lat"].notna() &
        (abs(records["centroid_lat"] - SENTINEL_LAT) > SENTINEL_TOL)
    ].copy()
    valid_rec["_dist"] = valid_rec.apply(
        lambda r: haversine(clat, clon, float(r["centroid_lat"]), float(r["centroid_lon"])),
        axis=1,
    )

    dc = spatial[spatial["confirmed_data_centre_records"] > 0]

    # ── A. Nearest confirmed DC distance ──────────────────────────────────────
    nearest_dc = dc.nsmallest(1, "_dist") if not dc.empty else pd.DataFrame()
    nearest_dc_name    = nearest_dc.iloc[0]["cluster_name"] if not nearest_dc.empty else None
    nearest_dc_dist_km = float(nearest_dc.iloc[0]["_dist"]) if not nearest_dc.empty else None
    nearest_dc_lpa     = nearest_dc.iloc[0]["lpa_name"] if not nearest_dc.empty else ""

    a_score = 0
    if nearest_dc_dist_km is not None:
        for threshold_km, pts in DC_DIST_SCORE:
            if nearest_dc_dist_km <= threshold_km:
                a_score = pts
                break

    # ── B. DC cluster density ─────────────────────────────────────────────────
    dc_1km  = int((dc["_dist"] <= 1.0).sum())
    dc_3km  = int((dc["_dist"] <= 3.0).sum())
    dc_5km  = int((dc["_dist"] <= 5.0).sum())
    dc_10km = int((dc["_dist"] <= 10.0).sum())

    b1 = min(dc_1km * DC_DENSITY_1KM_PER, DC_DENSITY_1KM_CAP)
    b2 = min(dc_3km * DC_DENSITY_3KM_PER, DC_DENSITY_3KM_CAP)
    b3 = min(dc_5km * DC_DENSITY_5KM_PER, DC_DENSITY_5KM_CAP)

    # ── C–F. Record-level signals ─────────────────────────────────────────────
    def rec_within(km: float, cats: list[str]) -> int:
        return int(valid_rec[valid_rec["signal_category"].isin(cats) & (valid_rec["_dist"] <= km)].shape[0])

    power_n   = rec_within(3, ["supporting_power_or_cooling"])
    telecoms_n = rec_within(3, ["telecoms_or_fibre"])
    industrial_n = rec_within(3, ["generic_industrial", "industrial_utility_context"])

    active_n = int(
        spatial[
            (spatial["active_or_recent_signal"] == True) &  # noqa: E712
            (spatial["cluster_confidence"].isin(["High", "Medium"])) &
            (spatial["_dist"] <= 5.0)
        ].shape[0]
    )

    c_score = min(power_n * POWER_COOLING_PER, POWER_COOLING_CAP)
    d_score = min(telecoms_n * TELECOMS_PER, TELECOMS_CAP)
    e_score = min(active_n * ACTIVE_PER, ACTIVE_CAP)
    f_score = min(industrial_n * INDUSTRIAL_PER, INDUSTRIAL_CAP)

    raw_score = a_score + b1 + b2 + b3 + c_score + d_score + e_score + f_score
    total = min(raw_score, TOTAL_CAP)

    # Nearest cluster across all categories (for coverage status)
    nearest_any_dist  = float(spatial["_dist"].min()) if not spatial.empty else None
    clusters_10km_all = int((spatial["_dist"] <= 10).sum())

    pld_coverage_status, pld_coverage_warning = compute_coverage_status(
        clat, clon, nearest_any_dist, clusters_10km_all
    )

    return {
        # identity
        "candidate_id":   str(candidate.get("internal_candidate_id", candidate.get("candidate_id", ""))),
        "candidate_name": str(candidate.get("display_name", candidate.get("candidate_name", ""))),
        "region":         str(candidate.get("region", "")),
        "candidate_lat":  clat,
        "candidate_lon":  clon,
        # DC proximity
        "nearest_confirmed_dc_cluster":      nearest_dc_name or "None",
        "nearest_confirmed_dc_lpa":          nearest_dc_lpa,
        "nearest_confirmed_dc_distance_km":  round(nearest_dc_dist_km, 3) if nearest_dc_dist_km is not None else None,
        "confirmed_dc_clusters_within_1km":  dc_1km,
        "confirmed_dc_clusters_within_3km":  dc_3km,
        "confirmed_dc_clusters_within_5km":  dc_5km,
        "confirmed_dc_clusters_within_10km": dc_10km,
        # Record-level signals
        "supporting_power_or_cooling_records_within_3km": power_n,
        "telecoms_or_fibre_records_within_3km":           telecoms_n,
        "industrial_or_utility_records_within_3km":       industrial_n,
        "active_or_recent_clusters_within_5km":           active_n,
        "total_planning_signal_records_within_3km": int((valid_rec["_dist"] <= 3).sum()),
        "total_planning_signal_records_within_5km": int((valid_rec["_dist"] <= 5).sum()),
        # Score components
        "nearest_dc_score":         a_score,
        "dc_density_1km_score":     b1,
        "dc_density_3km_score":     b2,
        "dc_density_5km_score":     b3,
        "power_cooling_score":      c_score,
        "telecoms_fibre_score":     d_score,
        "active_recent_score":      e_score,
        "industrial_utility_score": f_score,
        # Totals
        "raw_score":                   raw_score,
        "planning_intelligence_score": total,
        "score_label":                 score_label(total),
        # PLD coverage
        "nearest_any_pld_cluster_distance_km": round(nearest_any_dist, 3) if nearest_any_dist is not None else None,
        "clusters_within_10km":                clusters_10km_all,
        "pld_coverage_status":                 pld_coverage_status,
        "pld_coverage_warning":                pld_coverage_warning,
    }


def build_detail_rows(candidate: pd.Series, clusters: pd.DataFrame) -> list[dict]:
    clat = float(candidate["latitude"])
    clon = float(candidate["longitude"])
    cid  = str(candidate.get("internal_candidate_id", candidate.get("candidate_id", "")))

    spatial = clusters[clusters["has_valid_coordinates"] == True].copy()  # noqa: E712
    spatial["_dist"] = spatial.apply(
        lambda r: haversine(clat, clon, float(r["centroid_lat"]), float(r["centroid_lon"])),
        axis=1,
    )
    nearby = spatial[spatial["_dist"] <= 10].sort_values("_dist")

    rows = []
    for _, cl in nearby.iterrows():
        rows.append({
            "candidate_id":       cid,
            "candidate_name":     str(candidate.get("display_name", candidate.get("candidate_name", ""))),
            "candidate_lat":      clat,
            "candidate_lon":      clon,
            "cluster_id":         cl["cluster_id"],
            "cluster_name":       cl["cluster_name"],
            "lpa_name":           cl["lpa_name"],
            "distance_km":        round(float(cl["_dist"]), 3),
            "cluster_confidence": cl["cluster_confidence"],
            "confirmed_dc_records":  cl["confirmed_data_centre_records"],
            "likely_dc_records":     cl["likely_data_centre_records"],
            "power_cooling_records": cl["supporting_power_or_cooling_records"],
            "record_count":          cl["record_count"],
            "active_or_recent":      cl["active_or_recent_signal"],
            "latest_valid_date":     cl["latest_valid_date"],
            "centroid_lat":          cl["centroid_lat"],
            "centroid_lon":          cl["centroid_lon"],
        })
    return rows


def sanitise_scores(scores: pd.DataFrame, is_private: bool) -> pd.DataFrame:
    """
    Return a sanitised version of the scores DataFrame safe for external sharing.
    - Replaces candidate identifiers with Candidate A/B/C
    - Drops all confidential columns (id, name, exact coords, region, DC cluster names)
    - Retains score components, coverage status/warning, band counts
    """
    df = scores.copy()
    n = len(df)
    df = df.sort_values("planning_intelligence_score", ascending=False).reset_index(drop=True)

    # Anonymised ID and broad region
    df["anonymised_candidate_id"] = [
        f"Candidate {ALPHA[i]}" if i < len(ALPHA) else f"Candidate {i+1}" for i in range(n)
    ]
    df["candidate_label"] = df["anonymised_candidate_id"]

    # Broad region: keep only if not private (test candidates have no sensitive regions)
    if is_private:
        df["broad_region"] = ""  # drop region detail for private candidates
    else:
        df["broad_region"] = df.get("region", "")

    # Drop all confidential / identifying columns
    drop_cols = [
        "candidate_id", "candidate_name", "candidate_lat", "candidate_lon",
        "region",
        "nearest_confirmed_dc_cluster", "nearest_confirmed_dc_lpa",
        "coverage_warning",                 # legacy field name
        "nearest_any_cluster_distance_km",  # legacy field name
    ]
    df = df.drop(columns=[c for c in drop_cols if c in df.columns])

    # Round nearest DC distance to 1 d.p.
    if "nearest_confirmed_dc_distance_km" in df.columns:
        df["nearest_confirmed_dc_distance_km"] = df["nearest_confirmed_dc_distance_km"].apply(
            lambda x: round(float(x), 1) if pd.notna(x) else None
        )
    # Round nearest any cluster distance to 1 d.p.
    if "nearest_any_pld_cluster_distance_km" in df.columns:
        df["nearest_any_pld_cluster_distance_km"] = df["nearest_any_pld_cluster_distance_km"].apply(
            lambda x: round(float(x), 1) if pd.notna(x) else None
        )

    # Put anonymised ID first
    front = ["anonymised_candidate_id", "broad_region", "planning_intelligence_score",
             "score_label", "pld_coverage_status", "pld_coverage_warning"]
    rest  = [c for c in df.columns if c not in front + ["candidate_label"]]
    return df[[c for c in front + rest if c in df.columns]]


_UK_POSTCODE_RE = re.compile(
    r"\b[A-Z]{1,2}[0-9][0-9A-Z]?\s*[0-9][A-Z]{2}\b", re.IGNORECASE
)


def _strip_postcodes(text: str) -> str:
    """Remove UK postcodes from a string (PLD cluster names often contain them)."""
    return _UK_POSTCODE_RE.sub("", text).strip()


def sanitise_detail(detail: pd.DataFrame) -> pd.DataFrame:
    df = detail.copy()

    # Build per-candidate label map — use alphabetical order of candidate_id
    unique_ids = sorted(df["candidate_id"].unique())
    id_to_letter = {cid: f"Candidate {ALPHA[i]}" for i, cid in enumerate(unique_ids) if i < len(ALPHA)}

    df["candidate_label"] = df["candidate_id"].map(id_to_letter).fillna("Candidate ?")
    drop_cols = ["candidate_id", "candidate_name", "candidate_lat", "candidate_lon",
                 "centroid_lat", "centroid_lon"]
    df = df.drop(columns=[c for c in drop_cols if c in df.columns])

    # Strip postcodes from public PLD cluster names so they don't trip the leakage check
    if "cluster_name" in df.columns:
        df["cluster_name"] = df["cluster_name"].astype(str).apply(_strip_postcodes)

    # Round distances
    df["distance_km"] = df["distance_km"].apply(lambda x: round(float(x), 1) if pd.notna(x) else x)
    return df


def main() -> int:
    log.info("=== 15_candidate_proximity_scoring_v2.py: Scoring v2 ===")
    processed_dir = settings["paths"]["processed_dir"]
    private_dir   = root / "data" / "private"
    input_dir     = root / "data" / "input"

    candidates, source_path, is_private = resolve_input(private_dir, input_dir)
    if candidates.empty:
        log.error("No candidate input found.")
        return 1

    try:
        validate_candidate_input(candidates, is_private)
    except ValueError as exc:
        log.error(f"Candidate input validation failed: {exc}")
        return 1

    clusters = load_csv(processed_dir / "pld_site_clusters.csv")
    records  = load_csv(processed_dir / "validated_signal_records.csv")

    if clusters.empty:
        log.error("pld_site_clusters.csv missing. Run Phase 3 first.")
        return 1

    score_rows  : list[dict] = []
    detail_rows : list[dict] = []

    for _, cand in candidates.iterrows():
        label = str(cand.get("display_name", cand.get("candidate_name", cand.get("internal_candidate_id", ""))))
        log.info(f"Scoring v2: {label}")
        sr = compute_score_v2(cand, clusters, records)
        score_rows.append(sr)
        detail_rows.extend(build_detail_rows(cand, clusters))

    scores_df = pd.DataFrame(score_rows)
    detail_df = pd.DataFrame(detail_rows)

    # ── Internal outputs ──────────────────────────────────────────────────────
    save_csv(scores_df, processed_dir / "candidate_site_scores_v2_internal.csv")
    save_csv(detail_df, processed_dir / "candidate_proximity_results_v2_internal.csv")

    # ── Sanitised outputs ─────────────────────────────────────────────────────
    san_scores = sanitise_scores(scores_df, is_private)
    san_detail = sanitise_detail(detail_df)
    save_csv(san_scores, processed_dir / "candidate_site_scores_v2_sanitised.csv")
    save_csv(san_detail, processed_dir / "candidate_proximity_results_v2_sanitised.csv")

    # ── Summary ───────────────────────────────────────────────────────────────
    sorted_s  = scores_df.sort_values("planning_intelligence_score", ascending=False)
    top       = sorted_s.iloc[0]
    score_min = int(sorted_s["planning_intelligence_score"].min())
    score_max = int(sorted_s["planning_intelligence_score"].max())
    warned    = sorted_s[sorted_s["pld_coverage_warning"] != ""]

    print(f"\n{'='*60}")
    print(f"Scoring v2 Summary")
    print(f"  Input file           : {source_path}")
    print(f"  Private Orion input  : {'YES' if is_private else 'NO (test candidates)'}")
    print(f"  Template file used   : NO (template is documentation only)")
    print(f"  Candidates scored    : {len(scores_df)}")
    print(f"  Score range          : {score_min} – {score_max}")
    print(f"  PLD coverage warnings: {len(warned)}")
    print(f"  Top candidate: {top['candidate_name']} — {int(top['planning_intelligence_score'])}/100 ({top['score_label']})")
    print()
    for _, r in sorted_s.iterrows():
        warn_flag = " ⚠" if r["pld_coverage_warning"] else ""
        status = r.get("pld_coverage_status", "")
        print(f"  {r['candidate_name'][:38]:<38}  Score={int(r['planning_intelligence_score']):>3}  "
              f"A={r['nearest_dc_score']:>2} B1={r['dc_density_1km_score']:>2} "
              f"B2={r['dc_density_3km_score']:>2} B3={r['dc_density_5km_score']:>2} "
              f"C={r['power_cooling_score']:>2} D={r['telecoms_fibre_score']:>2} "
              f"E={r['active_recent_score']:>2} F={r['industrial_utility_score']:>2}  "
              f"[{status}]{warn_flag}")

    log.info(f"Scoring v2 complete: {len(scores_df)} candidates, range {score_min}–{score_max}, "
             f"{len(warned)} coverage warnings")
    log.info("=== 15_candidate_proximity_scoring_v2.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
