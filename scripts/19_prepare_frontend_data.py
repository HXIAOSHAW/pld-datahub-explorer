"""
Script 19: Prepare Frontend Data
=================================
Converts processed CSV outputs into frontend-ready JSON files.

Sanitised outputs go to: frontend/public/data/sanitised/
Internal outputs go to:  frontend/public/data/internal/  (only if internal CSVs exist)

Sanitised outputs strip all confidential fields.
Internal data is generated only if internal source CSVs are present.
"""

import csv
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
OUT_SANITISED = BASE_DIR / "frontend" / "public" / "data" / "sanitised"
OUT_INTERNAL = BASE_DIR / "frontend" / "public" / "data" / "internal"

OUT_SANITISED.mkdir(parents=True, exist_ok=True)
OUT_INTERNAL.mkdir(parents=True, exist_ok=True)

# ── helpers ───────────────────────────────────────────────────────────────────

def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        print(f"  [SKIP] {path.name} not found")
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_json(path: Path, data) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"  [OK]   {path.relative_to(BASE_DIR)}  ({len(data) if isinstance(data, list) else 'object'})")


def safe_int(val, default=0):
    try:
        return int(float(val)) if val not in (None, "", "nan") else default
    except (ValueError, TypeError):
        return default


def safe_float(val, default=None):
    try:
        return float(val) if val not in (None, "", "nan") else default
    except (ValueError, TypeError):
        return default


def safe_str(val, default=""):
    if val in (None, "nan", "NaN"):
        return default
    return str(val).strip()

# ── leakage guard on output ───────────────────────────────────────────────────

FORBIDDEN_PATTERNS = [
    r"ORION_",
    r"EdgeNebula",
    r"internal_candidate_id",
    r"confidential_notes",
    r"\b[A-Z]{1,2}\d[A-Z\d]? ?\d[A-Z]{2}\b",   # postcode pattern
]

def _check_leakage(label: str, data) -> None:
    text = json.dumps(data)
    for pat in FORBIDDEN_PATTERNS:
        if re.search(pat, text):
            raise ValueError(f"LEAKAGE DETECTED in {label}: pattern '{pat}' found")


# ── 1. dashboard_summary.json ─────────────────────────────────────────────────

def build_dashboard_summary(validated: list, clusters: list, scores: list) -> dict:
    total_validated = len(validated)
    total_clusters = len(clusters)
    coord_ready = sum(1 for r in clusters if safe_str(r.get("has_valid_coordinates")) == "True")
    null_coord_excluded = total_validated - sum(
        1 for r in validated if safe_float(r.get("centroid_lat")) is not None
    )
    high_conf = sum(1 for r in clusters if safe_str(r.get("cluster_confidence")) == "High")
    med_conf = sum(1 for r in clusters if safe_str(r.get("cluster_confidence")) == "Medium")
    confirmed_dc = sum(1 for r in validated if safe_str(r.get("signal_category")) == "confirmed_data_centre")
    likely_dc = sum(1 for r in validated if safe_str(r.get("signal_category")) == "likely_data_centre")
    candidate_count = len(scores)

    return {
        "total_validated_records": total_validated,
        "total_clusters": total_clusters,
        "coordinate_ready_clusters": coord_ready,
        "null_coordinate_records_excluded": null_coord_excluded,
        "high_confidence_clusters": high_conf,
        "medium_confidence_clusters": med_conf,
        "confirmed_data_centre_records": confirmed_dc,
        "likely_data_centre_records": likely_dc,
        "candidate_count": candidate_count,
        "data_source_name": "Planning London Datahub (PLD)",
        "last_generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


# ── 2. clusters.json ──────────────────────────────────────────────────────────

_POSTCODE_RE = re.compile(r'\b[A-Z]{1,2}\d[A-Z\d]? ?\d[A-Z]{2}\b')


def _strip_postcode(name: str) -> str:
    """Remove embedded UK postcodes from cluster display names."""
    return _POSTCODE_RE.sub('', name).strip().rstrip(',').strip()


def build_clusters(clusters: list) -> list:
    out = []
    for r in clusters:
        lat = safe_float(r.get("centroid_lat"))
        lon = safe_float(r.get("centroid_lon"))
        raw_name = safe_str(r.get("cluster_name"))
        out.append({
            "cluster_id":                    safe_str(r.get("cluster_id")),
            "cluster_name":                  _strip_postcode(raw_name),
            "borough":                       safe_str(r.get("lpa_name")),
            "centroid_lat":                  lat,
            "centroid_lon":                  lon,
            "has_valid_coordinates":         safe_str(r.get("has_valid_coordinates")) == "True",
            "record_count":                  safe_int(r.get("record_count")),
            "confirmed_data_centre_records": safe_int(r.get("confirmed_data_centre_records")),
            "likely_data_centre_records":    safe_int(r.get("likely_data_centre_records")),
            "supporting_power_or_cooling":   safe_int(r.get("supporting_power_or_cooling_records")),
            "telecoms_or_fibre_records":     safe_int(r.get("telecoms_or_fibre_records")),
            "generic_industrial_records":    safe_int(r.get("generic_industrial_records")),
            "server_room_records":           safe_int(r.get("server_room_records")),
            "latest_decision_date":          safe_str(r.get("latest_decision_date")),
            "active_or_recent_signal":       safe_str(r.get("active_or_recent_signal")) == "True",
            "cluster_confidence":            safe_str(r.get("cluster_confidence")),
        })
    return out


# ── 3. candidate_scores.json ─────────────────────────────────────────────────

SANITISED_SCORE_FIELDS = [
    "anonymised_candidate_id",
    "broad_region",
    "planning_intelligence_score",
    "score_label",
    "pld_coverage_status",
    "pld_coverage_warning",
    "nearest_confirmed_dc_distance_km",
    "confirmed_dc_clusters_within_1km",
    "confirmed_dc_clusters_within_3km",
    "confirmed_dc_clusters_within_5km",
    "active_or_recent_clusters_within_5km",
    "total_planning_signal_records_within_3km",
    "total_planning_signal_records_within_5km",
    "nearest_dc_score",
    "dc_density_1km_score",
    "dc_density_3km_score",
    "dc_density_5km_score",
    "power_cooling_score",
    "telecoms_fibre_score",
    "active_recent_score",
    "industrial_utility_score",
]

def build_candidate_scores(scores: list) -> list:
    out = []
    for r in scores:
        row = {}
        for f in SANITISED_SCORE_FIELDS:
            val = r.get(f, "")
            if f in ("planning_intelligence_score", "nearest_dc_score", "dc_density_1km_score",
                     "dc_density_3km_score", "dc_density_5km_score", "power_cooling_score",
                     "telecoms_fibre_score", "active_recent_score", "industrial_utility_score",
                     "confirmed_dc_clusters_within_1km", "confirmed_dc_clusters_within_3km",
                     "confirmed_dc_clusters_within_5km", "active_or_recent_clusters_within_5km",
                     "total_planning_signal_records_within_3km", "total_planning_signal_records_within_5km"):
                row[f] = safe_int(val)
            elif f in ("nearest_confirmed_dc_distance_km",):
                row[f] = safe_float(val)
            else:
                row[f] = safe_str(val)
        # derive a summary_interpretation
        score = row.get("planning_intelligence_score", 0)
        label = row.get("score_label", "")
        coverage = row.get("pld_coverage_status", "")
        warning = row.get("pld_coverage_warning", "")
        if warning:
            interp = f"Coverage caveat: {warning}. {label}."
        elif score >= 80:
            interp = f"Strong planning context present. {label}."
        elif score >= 50:
            interp = f"Moderate planning context. {label}."
        else:
            interp = f"Limited planning signal. {label}."
        row["summary_interpretation"] = interp
        out.append(row)
    return out


# ── 4. candidate_proximity.json ───────────────────────────────────────────────

SANITISED_PROXIMITY_FIELDS = [
    "cluster_id",
    "cluster_name",
    "borough",
    "distance_km",
    "cluster_confidence",
    "confirmed_dc_records",
    "likely_dc_records",
    "power_cooling_records",
    "record_count",
    "active_or_recent",
    "latest_valid_date",
    "candidate_label",
]

def build_candidate_proximity(proximity: list) -> list:
    out = []
    for r in proximity:
        row = {}
        for f in SANITISED_PROXIMITY_FIELDS:
            val = r.get(f, "")
            if f in ("distance_km",):
                row[f] = safe_float(val)
            elif f in ("confirmed_dc_records", "likely_dc_records", "power_cooling_records", "record_count"):
                row[f] = safe_int(val)
            elif f == "active_or_recent":
                row[f] = safe_str(val) == "True"
            else:
                row[f] = safe_str(val)
        out.append(row)
    return out


# ── 5. borough_summary.json ───────────────────────────────────────────────────

def build_borough_summary(borough_rows: list) -> list:
    out = []
    for r in borough_rows:
        out.append({
            "borough":                       safe_str(r.get("borough")),
            "unique_records":                safe_int(r.get("unique_records")),
            "confirmed_data_centre_count":   safe_int(r.get("confirmed_data_centre_count")),
            "likely_data_centre_count":      safe_int(r.get("likely_data_centre_count")),
            "high_confidence_count":         safe_int(r.get("high_confidence_count")),
            "supporting_power_or_cooling":   safe_int(r.get("supporting_power_or_cooling_count")),
            "telecoms_or_fibre_count":       safe_int(r.get("telecoms_or_fibre_count")),
        })
    return sorted(out, key=lambda x: x["unique_records"], reverse=True)


# ── 6. top_records.json ───────────────────────────────────────────────────────

TOP_RECORD_FIELDS = [
    "id",
    "borough",
    "site_name",
    "description",
    "valid_date",
    "decision_date",
    "decision",
    "signal_category",
    "signal_confidence",
    "relevance_score",
    "relevance_label",
]

def build_top_records(records: list) -> list:
    out = []
    for r in records:
        row = {f: safe_str(r.get(f, "")) for f in TOP_RECORD_FIELDS}
        row["relevance_score"] = safe_int(r.get("relevance_score"))
        # Strip postcodes from public address fields (public PLD data but keep clean)
        row["site_name"] = _strip_postcode(row.get("site_name", ""))
        desc = row.get("description", "")
        desc = _POSTCODE_RE.sub('', desc)
        row["description_short"] = desc[:200] + "…" if len(desc) > 200 else desc
        del row["description"]  # only expose truncated version
        out.append(row)
    return out


# ── internal passthrough ──────────────────────────────────────────────────────

def build_internal_scores(scores: list) -> list:
    """Pass through internal scores — strip only the most sensitive identity fields."""
    STRIP = {"uprn", "lpa_app_no", "postcode", "source"}
    out = []
    for r in scores:
        row = {k: v for k, v in r.items() if k not in STRIP}
        out.append(row)
    return out


def build_internal_proximity(proximity: list) -> list:
    STRIP = {"source"}
    out = []
    for r in proximity:
        row = {k: v for k, v in r.items() if k not in STRIP}
        out.append(row)
    return out


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    print("\n=== Script 19: Prepare Frontend Data ===\n")

    validated = read_csv(DATA_DIR / "validated_signal_records.csv")
    clusters  = read_csv(DATA_DIR / "pld_site_clusters.csv")
    borough   = read_csv(DATA_DIR / "borough_signal_counts_deduped.csv")
    scores_s  = read_csv(DATA_DIR / "candidate_site_scores_v2_sanitised.csv")
    prox_s    = read_csv(DATA_DIR / "candidate_proximity_results_v2_sanitised.csv")
    top_rec   = read_csv(DATA_DIR / "top_relevant_records.csv")
    top_20    = read_csv(DATA_DIR / "top_20_manual_review_records.csv")

    # merge top records lists (deduplicate by id)
    top_all = {r.get("id", ""): r for r in top_rec + top_20}
    top_merged = list(top_all.values())

    print("Building sanitised outputs…")

    summary = build_dashboard_summary(validated, clusters, scores_s)
    _check_leakage("dashboard_summary", summary)
    write_json(OUT_SANITISED / "dashboard_summary.json", summary)

    clusters_json = build_clusters(clusters)
    _check_leakage("clusters", clusters_json)
    write_json(OUT_SANITISED / "clusters.json", clusters_json)

    scores_json = build_candidate_scores(scores_s)
    _check_leakage("candidate_scores", scores_json)
    write_json(OUT_SANITISED / "candidate_scores.json", scores_json)

    prox_json = build_candidate_proximity(prox_s)
    _check_leakage("candidate_proximity", prox_json)
    write_json(OUT_SANITISED / "candidate_proximity.json", prox_json)

    borough_json = build_borough_summary(borough)
    _check_leakage("borough_summary", borough_json)
    write_json(OUT_SANITISED / "borough_summary.json", borough_json)

    top_json = build_top_records(top_merged)
    _check_leakage("top_records", top_json)
    write_json(OUT_SANITISED / "top_records.json", top_json)

    # ── internal (optional) ──────────────────────────────────────────────────
    scores_i_path = DATA_DIR / "candidate_site_scores_v2_internal.csv"
    prox_i_path   = DATA_DIR / "candidate_proximity_results_v2_internal.csv"

    if scores_i_path.exists() and prox_i_path.exists():
        print("\nBuilding internal outputs (internal CSVs found)…")
        scores_i = read_csv(scores_i_path)
        prox_i   = read_csv(prox_i_path)

        int_scores = build_internal_scores(scores_i)
        write_json(OUT_INTERNAL / "candidate_scores_internal.json", int_scores)

        int_prox = build_internal_proximity(prox_i)
        write_json(OUT_INTERNAL / "candidate_proximity_internal.json", int_prox)

        print("  Internal data written. Do NOT share externally.")
    else:
        print("\n  [INFO] Internal CSVs not found — skipping internal data generation.")

    print("\n=== Done. All sanitised JSON files written. ===\n")


if __name__ == "__main__":
    main()
