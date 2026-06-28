"""
scripts/13_generate_candidate_site_cards.py
--------------------------------------------
Phase 3: Generate human-readable intelligence cards for each candidate site.

Each card is evidence-led, concise, and states clearly what PLD can and
cannot tell us. No overclaiming.

Output: reports/phase3_proximity/Candidate_Site_Intelligence_Cards.md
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


def _safe(val, default="—") -> str:
    if val is None or (isinstance(val, float) and str(val) == "nan"):
        return default
    return str(val).strip() or default


def format_distance(km) -> str:
    if km is None or (isinstance(km, float) and str(km) == "nan"):
        return "not determined"
    try:
        k = float(km)
        return f"{k:.1f} km"
    except (TypeError, ValueError):
        return "not determined"


def interpret_score(score: int, dc_3km: int, dc_5km: int, dc_10km: int, nearest_dist_km) -> str:
    """Generate a plain-English planning intelligence interpretation."""
    parts = []

    if dc_3km > 0:
        parts.append(
            f"The site sits within **3 km** of {dc_3km} confirmed data centre planning cluster(s). "
            "This is within the range where shared power infrastructure, cooling plant, and fibre "
            "connectivity are commonly co-located in practice."
        )
    elif dc_5km > 0:
        parts.append(
            f"The site is within **5 km** of {dc_5km} confirmed data centre planning cluster(s). "
            "This places it on the edge of an established or emerging data centre zone."
        )
    elif dc_10km > 0:
        parts.append(
            f"The nearest confirmed data centre cluster is within **10 km**. "
            "This indicates proximity to a data centre zone but not within a tight operational cluster."
        )
    else:
        parts.append(
            "No confirmed data centre planning records were found within 10 km of this candidate. "
            "This may reflect a genuine absence of data centre activity, or it may reflect the "
            "limits of the 13-borough sample used in Phase 1/2."
        )

    if nearest_dist_km is not None:
        try:
            if float(nearest_dist_km) < 1.0:
                parts.append(
                    "The nearest confirmed DC cluster is under 1 km away — "
                    "this candidate is effectively co-located with an established data centre site."
                )
        except (TypeError, ValueError):
            pass

    return " ".join(parts)


def format_card(rank: int, score_row: pd.Series, nearby_clusters: pd.DataFrame) -> str:
    cid = _safe(score_row.get("candidate_id"))
    name = _safe(score_row.get("candidate_name"))
    lat = score_row.get("candidate_lat")
    lon = score_row.get("candidate_lon")
    coord_str = f"{lat:.5f}, {lon:.5f}" if lat and not pd.isna(lat) else "—"
    intel_score = int(score_row.get("planning_intelligence_score", 0))
    score_lbl = _safe(score_row.get("score_label"))
    nearest_dc = _safe(score_row.get("nearest_confirmed_dc_cluster"))
    nearest_dist = format_distance(score_row.get("nearest_confirmed_dc_distance_km"))
    breakdown = _safe(score_row.get("score_breakdown"))
    notes = _safe(score_row.get("notes", ""), default="")

    dc_3km = int(score_row.get("confirmed_dc_clusters_within_3km", 0))
    dc_5km = int(score_row.get("confirmed_dc_clusters_within_5km", 0))
    dc_10km = int(score_row.get("confirmed_dc_clusters_within_10km", 0))
    power_3km = int(score_row.get("supporting_power_or_cooling_records_within_3km", 0))
    telecoms_3km = int(score_row.get("telecoms_or_fibre_records_within_3km", 0))
    active_5km = int(score_row.get("active_or_recent_clusters_within_5km", 0))
    total_3km = int(score_row.get("total_planning_signal_records_within_3km", 0))
    total_5km = int(score_row.get("total_planning_signal_records_within_5km", 0))

    interpretation = interpret_score(intel_score, dc_3km, dc_5km, dc_10km,
                                     score_row.get("nearest_confirmed_dc_distance_km"))

    # Nearby clusters table
    if not nearby_clusters.empty:
        top_nearby = nearby_clusters.sort_values("distance_km").head(8)
        cluster_lines = [
            "| Cluster | Borough | Distance | DC Records | Active | Confidence |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for _, cl in top_nearby.iterrows():
            active_str = "Yes" if cl.get("active_or_recent") else "No"
            cluster_lines.append(
                f"| {_safe(cl.get('cluster_name'))[:55]} "
                f"| {_safe(cl.get('lpa_name'))} "
                f"| {format_distance(cl.get('distance_km'))} "
                f"| {int(cl.get('confirmed_dc_records', 0))} "
                f"| {active_str} "
                f"| {_safe(cl.get('cluster_confidence'))} |"
            )
        cluster_table = "\n".join(cluster_lines)
    else:
        cluster_table = "_No clusters within 10 km._"

    # Score bar
    bar_filled = int(intel_score / 5)
    bar = "█" * bar_filled + "░" * (20 - bar_filled)
    score_bar = f"`{bar}` {intel_score}/100"

    return f"""
---

## {rank}. {name}

**Candidate ID:** {cid}  
**Coordinates:** {coord_str}  
**Context:** {notes}

### Planning Intelligence Score

| | |
| --- | --- |
| **Score** | {intel_score} / 100 |
| **Label** | {score_lbl} |
| **Visual** | {score_bar} |

**Score breakdown:**  
{breakdown}

### Nearest Confirmed Data Centre Cluster

**{nearest_dc}** — {nearest_dist}

### Signal Summary (from PLD planning records)

| Signal Type | Count within 3 km | Count within 5 km |
| --- | --- | --- |
| Confirmed data centre clusters | {dc_3km} | {dc_5km} |
| Supporting power / cooling records | {power_3km} | — |
| Telecoms / fibre records | {telecoms_3km} | — |
| Active / recent clusters (2023+) | — | {active_5km} |
| All planning signal records | {total_3km} | {total_5km} |

### Nearby Planning Clusters (within 10 km)

{cluster_table}

### Interpretation

{interpretation}

### What PLD Does NOT Tell Us

- ❌ Available power capacity (MW) or grid connection feasibility
- ❌ Dark fibre or carrier-grade connectivity routes
- ❌ Commercial land or building availability
- ❌ Site-level planning constraints (flood risk, heritage, air quality)
- ❌ Whether existing data centres are at capacity or accepting co-location
- ❌ Operational feasibility for any specific AI infrastructure configuration

### Recommended Next Validation Steps

1. Verify the planning applications for nearby confirmed DC clusters on the LPA portal.
2. Check National Grid zone and available capacity for this grid square.
3. Review local planning policy for industrial and technical land uses.
4. If commercial site selection is relevant: consult a property agent for market availability.
5. For Orion-adjacent use: record this candidate's planning context score for comparative ranking.

---
"""


def main() -> int:
    log.info("=== 13_generate_candidate_site_cards.py: Site intelligence cards ===")
    processed_dir = settings["paths"]["processed_dir"]
    phase3_dir = root / "reports" / "phase3_proximity"
    ensure_dir(phase3_dir)

    scores = load_csv(processed_dir / "candidate_site_scores.csv")
    detail = load_csv(processed_dir / "candidate_proximity_results.csv")
    clusters = load_csv(processed_dir / "pld_site_clusters.csv")

    if scores.empty:
        log.error("candidate_site_scores.csv not found. Run script 12 first.")
        return 1

    today = date.today().isoformat()
    lines = [
        "# Candidate Site Intelligence Cards",
        "",
        f"**Generated:** {today}  ",
        "**Project:** pld_datahub_explorer — Phase 3 Proximity Scoring  ",
        "**Classification:** Personal research / Orion-adjacent  ",
        "",
        "## Purpose",
        "",
        "Each card summarises the planning intelligence context for a candidate AI infrastructure site, "
        "derived from Planning London Datahub records within configurable distance bands.",
        "",
        "**These cards are planning context intelligence, not site feasibility assessments.** "
        "PLD planning records indicate where data centre and infrastructure development has been "
        "approved or proposed — they do not assess power availability, commercial viability, "
        "or operational suitability.",
        "",
        "## Score Interpretation Guide",
        "",
        "| Score Range | Label | Interpretation |",
        "| --- | --- | --- |",
        "| 75–100 | Very strong | Multiple confirmed DC clusters and infrastructure signals within 3–5 km |",
        "| 50–74  | Strong      | Confirmed DC cluster within 5 km with supporting infrastructure signals |",
        "| 25–49  | Moderate    | DC cluster within 10 km or good infrastructure signals without direct DC evidence |",
        "| 1–24   | Weak        | Distant DC signals or infrastructure-only signals |",
        "| 0      | None        | No relevant planning signals within 10 km |",
        "",
        "**Score components:**",
        "- +30 if confirmed DC cluster within 3 km",
        "- +20 if confirmed DC cluster within 5 km (exclusive)",
        "- +10 if confirmed DC cluster within 10 km (exclusive)",
        "- +15 if supporting power/cooling records within 3 km",
        "- +10 if telecoms/fibre records within 3 km",
        "- +10 if active/recent clusters (2023+) within 5 km",
        "- +5 if industrial/utility records within 3 km",
        "",
        "---",
        "",
        "## Candidate Site Cards",
    ]

    sorted_scores = scores.sort_values("planning_intelligence_score", ascending=False).reset_index(drop=True)

    for rank, (_, score_row) in enumerate(sorted_scores.iterrows(), start=1):
        cid = str(score_row.get("candidate_id", ""))
        nearby = detail[detail["candidate_id"] == cid] if not detail.empty else pd.DataFrame()
        lines.append(format_card(rank, score_row, nearby))

    lines += [
        "---",
        "",
        "## Limitations of This Analysis",
        "",
        "- Planning signal counts are based on a **50-record sample per borough** (API query limit).",
        "  The full dataset may contain more relevant records.",
        "- **100 of 693 validated records carry a null sentinel coordinate** `(49.766807, -7.55716)` "
        "  and are excluded from proximity calculations.",
        "- The borough scan covers **13 London boroughs only**. Significant DC activity outside "
        "  these boroughs (e.g. Harrow, Waltham Forest, Redbridge) may be missed.",
        "- Planning records describe intent at time of submission. Sites may have been built, "
        "  modified, or abandoned since the application.",
        "- Cluster grouping is based on normalised site name matching — different name formats "
        "  for the same physical site may create separate clusters.",
        "",
        "---",
        "_This document is part of the Planning London Datahub personal research project. "
        "It is not a product of any company system._",
    ]

    out = safe_write_text(phase3_dir / "Candidate_Site_Intelligence_Cards.md", "\n".join(lines))
    log.info(f"Site intelligence cards saved: {out}")

    print(f"\n--- Candidate Site Intelligence Cards ---")
    print(f"  Cards generated: {len(sorted_scores)}")
    for _, r in sorted_scores.iterrows():
        print(f"  {r['candidate_id']:<12} {r['candidate_name'][:40]:<40}  "
              f"Score={r['planning_intelligence_score']:>3}  {r['score_label']}")
    print(f"  Output: {out}")

    log.info("=== 13_generate_candidate_site_cards.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
