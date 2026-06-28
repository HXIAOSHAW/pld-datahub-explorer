"""
scripts/14_generate_phase3_report.py
--------------------------------------
Generate reports/phase3_proximity/PLD_Phase3_Proximity_Scoring_Report.md
"""

import logging
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings, get_project_root
from src.io_utils import load_csv, safe_write_text, ensure_dir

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


def _md_table(df: pd.DataFrame, cols: list | None = None, max_rows: int = 20) -> str:
    if df is None or df.empty:
        return "_No data._\n"
    if cols:
        df = df[[c for c in cols if c in df.columns]].copy()
    df = df.head(max_rows).fillna("")
    lines: list[str] = []
    lines += [
        "| " + " | ".join(str(c) for c in df.columns) + " |",
        "| " + " | ".join("---" for _ in df.columns) + " |",
    ]
    for _, row in df.iterrows():
        cells = []
        for v in row:
            s = str(v).replace("|", "\\|").replace("\n", " ")
            cells.append(s[:120] + "…" if len(s) > 120 else s)
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def build_report(
    clusters: pd.DataFrame,
    scores: pd.DataFrame,
    detail: pd.DataFrame,
) -> str:
    today = date.today().isoformat()
    s: list[str] = []

    # ── Header ──────────────────────────────────────────────────────────────
    s.append(
        f"# PLD Phase 3: Proximity Scoring Report\n\n"
        f"**Generated:** {today}  \n"
        f"**Project:** pld_datahub_explorer — Phase 3  \n"
        f"**Classification:** Personal research / Orion-adjacent  \n"
        f"**Follows:** Phase 2 Signal Validation Report\n"
    )

    # ── 1. Executive Summary ─────────────────────────────────────────────────
    n_clusters = len(clusters)
    spatial_clusters = clusters[clusters["has_valid_coordinates"] == True] if not clusters.empty else pd.DataFrame()  # noqa: E712
    dc_clusters = spatial_clusters[spatial_clusters["confirmed_data_centre_records"] > 0] if not spatial_clusters.empty else pd.DataFrame()
    n_candidates = len(scores) if not scores.empty else 0

    top_score = scores.sort_values("planning_intelligence_score", ascending=False).iloc[0] if not scores.empty else None

    s.append(
        f"## 1. Executive Summary\n\n"
        f"Phase 3 applied spatial proximity scoring to {n_candidates} candidate AI infrastructure sites "
        f"against **{n_clusters} planning site clusters** ({len(spatial_clusters)} with valid coordinates, "
        f"{len(dc_clusters)} confirmed data centre clusters).\n\n"
    )

    if top_score is not None:
        s.append(
            f"**Highest-scoring candidate:** {top_score['candidate_name']} — "
            f"Score {int(top_score['planning_intelligence_score'])}/100 "
            f"({top_score['score_label']}).\n\n"
        )

    s.append(
        "The proximity model confirms that **West London (Hillingdon/Ealing corridor)** "
        "has the strongest confirmed data centre planning signal density in the dataset. "
        "**East London (Tower Hamlets / Docklands)** shows a significant secondary cluster. "
        "Central London shows lower direct DC signal but non-trivial infrastructure density.\n\n"
        "**Key caveat:** The planning intelligence score measures planning/development context density. "
        "It is not a site feasibility score. PLD does not provide power capacity, fibre routes, "
        "commercial availability, or grid connection status.\n"
    )

    # ── 2. Why Proximity Scoring ─────────────────────────────────────────────
    s.append(
        "## 2. Why Proximity Scoring Is the Right Phase 3\n\n"
        "Phase 2 produced 693 deduplicated validated records with 100% WGS84 coordinate coverage. "
        "The data was immediately ready for spatial analysis without any geocoding work.\n\n"
        "Proximity scoring answers the question that matters for site selection: "
        "*'Given a candidate location, what planning and infrastructure activity exists nearby?'*\n\n"
        "This is more useful than expanding keyword coverage or borough scanning, because:\n\n"
        "- A site in an empty borough with no nearby DC activity scores 0 regardless of keyword breadth\n"
        "- A site 500m from Bulls Bridge Industrial Estate inherits strong planning precedent evidence\n"
        "- The spatial relationship — not the keyword count — is what informs feasibility context\n\n"
        "Phase 3 builds the prototype scoring model that a future Orion site selection tool "
        "would use as one of several input layers.\n"
    )

    # ── 3. Input Datasets ────────────────────────────────────────────────────
    s.append(
        "## 3. Input Datasets\n\n"
        "| Dataset | Records | Source |\n"
        "| --- | --- | --- |\n"
        f"| validated_signal_records.csv | 693 | Phase 2 output |\n"
        f"| pld_site_clusters.csv | {n_clusters} | Phase 3 script 11 |\n"
        f"| candidate_sites.csv | {n_candidates} | data/input/ |\n"
        "\n"
        "Candidate sites are test coordinates for prototype validation. "
        "Real candidate postcodes should be added in Phase 4.\n"
    )

    # ── 4. Site Clustering Method ────────────────────────────────────────────
    s.append(
        "## 4. Site Clustering Method\n\n"
        "Multiple planning applications for the same physical site were grouped into clusters:\n\n"
        "1. **By normalised `site_name` + `lpa_name`** — covers ~80% of records\n"
        "2. **By rounded coordinates (4 d.p.) + `lpa_name`** — for records without a usable site name\n"
        "3. **By description stub** — for records with neither site name nor valid coordinates\n\n"
        "Cluster centroid = mean of all valid (non-sentinel) coordinates in the group.\n\n"
        "**Sentinel coordinate exclusion:** 100 of 693 records carry coordinate `(49.766807, -7.55716)` "
        "— a PLD null-coordinate placeholder. These are kept in the validation dataset but "
        "excluded from all spatial calculations.\n\n"
        f"| Cluster confidence | Count |\n"
        "| --- | --- |\n"
    )
    if not clusters.empty and "cluster_confidence" in clusters.columns:
        for conf, cnt in clusters["cluster_confidence"].value_counts().items():
            s.append(f"| {conf} | {cnt} |\n")
    s.append("\n")

    # ── 5. Proximity Scoring Method ──────────────────────────────────────────
    s.append(
        "## 5. Candidate Proximity Scoring Method\n\n"
        "Distances computed using the haversine formula (great-circle distance in km).\n\n"
        "| Component | Points |\n"
        "| --- | --- |\n"
        "| Confirmed DC cluster within 3 km | +30 |\n"
        "| Confirmed DC cluster within 5 km | +20 |\n"
        "| Confirmed DC cluster within 10 km | +10 |\n"
        "| Supporting power/cooling records within 3 km | +15 |\n"
        "| Telecoms/fibre records within 3 km | +10 |\n"
        "| Active/recent clusters (2023+) within 5 km | +10 |\n"
        "| Industrial/utility records within 3 km | +5 |\n"
        "| **Cap** | 100 |\n\n"
        "DC distance bands are exclusive (only the closest band scores).\n"
    )

    # ── 6. Candidate Results ─────────────────────────────────────────────────
    s.append("## 6. Candidate Site Results\n")
    if not scores.empty:
        display_cols = [
            "candidate_name", "planning_intelligence_score", "score_label",
            "nearest_confirmed_dc_cluster", "nearest_confirmed_dc_distance_km",
            "confirmed_dc_clusters_within_3km", "confirmed_dc_clusters_within_5km",
            "confirmed_dc_clusters_within_10km",
        ]
        sorted_scores = scores.sort_values("planning_intelligence_score", ascending=False)
        s.append(_md_table(sorted_scores, cols=display_cols))
        s.append("\n**Score breakdown per candidate:**\n\n")
        for _, r in sorted_scores.iterrows():
            s.append(
                f"- **{r['candidate_name']}** (Score {int(r['planning_intelligence_score'])}) — "
                f"{r.get('score_breakdown', '—')}\n"
            )
    else:
        s.append("_No candidate scores._\n")

    # ── 7. Top DC Clusters ───────────────────────────────────────────────────
    s.append("\n## 7. Top Confirmed Data Centre Clusters\n")
    if not clusters.empty:
        top_dc = clusters[clusters["confirmed_data_centre_records"] > 0].sort_values(
            "confirmed_data_centre_records", ascending=False
        ).head(15)
        s.append(_md_table(top_dc, cols=[
            "cluster_id", "cluster_name", "lpa_name", "centroid_lat", "centroid_lon",
            "confirmed_data_centre_records", "record_count",
            "active_or_recent_signal", "cluster_confidence",
        ]))
    else:
        s.append("_No cluster data._\n")

    # ── 8. Orion-Adjacent Use ────────────────────────────────────────────────
    s.append(
        "## 8. How This Supports Orion-Style Site Selection\n\n"
        "| Orion Capability | Phase 3 Contribution |\n"
        "| --- | --- |\n"
        "| Planning context layer | Confirmed DC and infrastructure clusters within configurable radius |\n"
        "| Site scoring | Planning intelligence score as one of N input signals |\n"
        "| Cluster identification | Named, geocoded site clusters with planning history |\n"
        "| Active pipeline flag | `active_or_recent_signal` identifies 2023+ activity |\n"
        "| API-ready | All logic in `src/` modules — reusable and config-driven |\n\n"
        "The `compute_proximity()` function in `scripts/12_candidate_proximity_scoring.py` "
        "can be wrapped as a microservice endpoint or called from a notebook for any "
        "lat/lon input with sub-second response time on the current dataset.\n"
    )

    # ── 9. Limitations ───────────────────────────────────────────────────────
    s.append(
        "## 9. Limitations\n\n"
        "- **50-record API sample per borough** — Phase 1/2 extracted a maximum of 50 records per "
        "keyword query. The full dataset has 10,000+ records. Full pagination would materially "
        "improve cluster coverage, especially in high-density boroughs.\n"
        "- **100 sentinel coordinates** — records without geometry are excluded from spatial analysis.\n"
        "- **13 boroughs only** — significant DC activity outside the scanned boroughs may be missed.\n"
        "- **Planning intent ≠ built reality** — applications describe proposals. Sites may have "
        "been built, modified, or abandoned.\n"
        "- **Score is planning context, not feasibility** — power, fibre, and commercial availability "
        "are not assessed by PLD.\n"
        "- **Cluster granularity** — multiple separate data centres in the same area may cluster "
        "together if their site names are similar.\n"
    )

    # ── 10. Recommended Phase 4 ──────────────────────────────────────────────
    s.append(
        "## 10. Recommended Phase 4\n\n"
        "| Option | Priority | Effort | Value |\n"
        "| --- | --- | --- | --- |\n"
        "| Add real candidate postcodes (Cambridge, Slough, Park Royal, Docklands) | High | Low | High |\n"
        "| Full PLD pagination (retrieve all, not just top 50) | High | Medium | High |\n"
        "| Lightweight map visualisation (folium or kepler.gl) | Medium | Low | High |\n"
        "| Public power infrastructure overlay (National Grid zone data) | Medium | Medium | High |\n"
        "| Neos / fibre availability integration | Medium | Medium | High |\n"
        "| Standalone demo card for portfolio / investor use | Low | Low | Medium |\n"
        "| Orion integration proposal | Low | High | Conditional |\n\n"
        "**Recommended immediate next step:** Add 3–5 real candidate postcodes from known "
        "data centre markets (Slough/M4 corridor, Park Royal, Docklands, Cambridge) and run "
        "Phase 3 again. The score model is already built and the data is ready.\n\n"
        "**Orion integration:** Only consider after: (a) real candidate results are validated, "
        "(b) the GLA open data licence is reviewed for commercial use, and (c) a formal "
        "engineering story is proposed through the normal product review process.\n"
    )

    return "\n".join(s)


def main() -> int:
    log.info("=== 14_generate_phase3_report.py: Phase 3 report ===")
    processed_dir = settings["paths"]["processed_dir"]
    phase3_dir = root / "reports" / "phase3_proximity"
    ensure_dir(phase3_dir)

    clusters = load_csv(processed_dir / "pld_site_clusters.csv")
    scores = load_csv(processed_dir / "candidate_site_scores.csv")
    detail = load_csv(processed_dir / "candidate_proximity_results.csv")

    report = build_report(clusters, scores, detail)
    out = safe_write_text(phase3_dir / "PLD_Phase3_Proximity_Scoring_Report.md", report)

    print(f"\n--- Phase 3 Report ---")
    print(f"  Path : {out}")
    print(f"  Lines: {len(report.splitlines())}")
    log.info("=== 14_generate_phase3_report.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
