"""
scripts/16_generate_candidate_site_cards_v2.py
------------------------------------------------
Phase 4: Generate internal and sanitised intelligence cards from scoring v2.

Internal  → reports/phase4_real_candidates/internal/Internal_Candidate_Site_Intelligence_Cards_v2.md
Sanitised → reports/phase4_real_candidates/sanitised/Sanitised_Candidate_Site_Intelligence_Cards_v2.md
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

ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _s(val, default="—") -> str:
    if val is None or (isinstance(val, float) and str(val) in ("nan", "inf")):
        return default
    return str(val).strip() or default


def _dist(km) -> str:
    if km is None or (isinstance(km, float) and str(km) in ("nan", "inf")):
        return "not determined"
    try:
        return f"{float(km):.1f} km"
    except (TypeError, ValueError):
        return "not determined"


def score_bar(score: int) -> str:
    filled = int(score / 5)
    return f"`{'█' * filled}{'░' * (20 - filled)}` {score}/100"


def _interpretation(row: pd.Series, dc_3km: int, dc_5km: int, dc_10km: int) -> str:
    parts = []
    score = int(row.get("planning_intelligence_score", 0))
    dist  = row.get("nearest_confirmed_dc_distance_km")

    if dc_3km > 0:
        parts.append(
            f"This candidate sits within **3 km** of **{dc_3km}** confirmed data centre planning "
            f"cluster(s), placing it firmly within an established or emerging data centre zone. "
            f"The nearest confirmed cluster is {_dist(dist)} away."
        )
    elif dc_5km > 0:
        parts.append(
            f"The candidate is within **5 km** of **{dc_5km}** confirmed data centre cluster(s). "
            f"The planning precedent for data centre development in this vicinity exists, "
            f"though the candidate is not within the densest zone."
        )
    elif dc_10km > 0:
        parts.append(
            f"The nearest confirmed data centre cluster is {_dist(dist)} away. "
            f"Planning precedent for data centre development exists in the wider area but "
            f"this candidate is outside the core cluster zone."
        )
    else:
        parts.append(
            "No confirmed data centre planning records were found within 10 km. "
            "This may reflect absence of DC activity in this area, or may reflect the "
            "13-borough PLD sampling boundary used in Phase 1/2."
        )

    cov = str(row.get("pld_coverage_warning", row.get("coverage_warning", "")))
    if cov:
        parts.append(f"\n\n> **PLD Coverage Note:** {cov}")

    return " ".join(parts)


def format_cluster_table(nearby: pd.DataFrame) -> str:
    if nearby.empty:
        return "_No clusters within 10 km._"
    top = nearby.sort_values("distance_km").head(8)
    rows = [
        "| Cluster | Borough | Distance | DC Records | Active | Confidence |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for _, cl in top.iterrows():
        rows.append(
            f"| {_s(cl.get('cluster_name'))[:55]} "
            f"| {_s(cl.get('lpa_name'))} "
            f"| {_dist(cl.get('distance_km'))} "
            f"| {int(cl.get('confirmed_dc_records', 0))} "
            f"| {'Yes' if cl.get('active_or_recent') else 'No'} "
            f"| {_s(cl.get('cluster_confidence'))} |"
        )
    return "\n".join(rows)


def format_internal_card(rank: int, row: pd.Series, nearby: pd.DataFrame) -> str:
    score = int(row.get("planning_intelligence_score", 0))
    dc_3km  = int(row.get("confirmed_dc_clusters_within_3km", 0))
    dc_5km  = int(row.get("confirmed_dc_clusters_within_5km", 0))
    dc_10km = int(row.get("confirmed_dc_clusters_within_10km", 0))

    breakdown_lines = "\n".join([
        f"| A — Nearest DC distance     | +{int(row.get('nearest_dc_score', 0))} |",
        f"| B1 — DC density ≤1 km       | +{int(row.get('dc_density_1km_score', 0))} |",
        f"| B2 — DC density ≤3 km       | +{int(row.get('dc_density_3km_score', 0))} |",
        f"| B3 — DC density ≤5 km       | +{int(row.get('dc_density_5km_score', 0))} |",
        f"| C — Power/cooling ≤3 km     | +{int(row.get('power_cooling_score', 0))} |",
        f"| D — Telecoms/fibre ≤3 km    | +{int(row.get('telecoms_fibre_score', 0))} |",
        f"| E — Active clusters ≤5 km   | +{int(row.get('active_recent_score', 0))} |",
        f"| F — Industrial/utility ≤3 km| +{int(row.get('industrial_utility_score', 0))} |",
    ])

    return f"""
---

## {rank}. {_s(row.get('candidate_name'))} `[{_s(row.get('candidate_id'))}]`

**Region:** {_s(row.get('region'))}  
**Coordinates:** {row.get('candidate_lat', '—')}, {row.get('candidate_lon', '—')}

### Planning Intelligence Score (v2)

| | |
| --- | --- |
| **Score** | {score} / 100 |
| **Label** | {_s(row.get('score_label'))} |
| **Visual** | {score_bar(score)} |

**Score breakdown:**

| Component | Points |
| --- | --- |
{breakdown_lines}
| **Raw total** | {int(row.get('raw_score', score))} |
| **Capped total** | **{score}** |

### DC Proximity

- Nearest confirmed DC cluster: **{_s(row.get('nearest_confirmed_dc_cluster'))}** [{_s(row.get('nearest_confirmed_dc_lpa'))}] — {_dist(row.get('nearest_confirmed_dc_distance_km'))}
- Confirmed DC clusters within 1 km: **{int(row.get('confirmed_dc_clusters_within_1km', 0))}**
- Confirmed DC clusters within 3 km: **{dc_3km}**
- Confirmed DC clusters within 5 km: **{dc_5km}**
- Confirmed DC clusters within 10 km: **{dc_10km}**

### Supporting Infrastructure (within 3 km)

- Power/cooling records: **{int(row.get('supporting_power_or_cooling_records_within_3km', 0))}**
- Telecoms/fibre records: **{int(row.get('telecoms_or_fibre_records_within_3km', 0))}**
- Industrial/utility records: **{int(row.get('industrial_or_utility_records_within_3km', 0))}**
- Active/recent clusters within 5 km: **{int(row.get('active_or_recent_clusters_within_5km', 0))}**
- All planning signal records within 3 km: **{int(row.get('total_planning_signal_records_within_3km', 0))}**

### Nearby Planning Clusters (≤10 km)

{format_cluster_table(nearby)}

### Interpretation

{_interpretation(row, dc_3km, dc_5km, dc_10km)}

### What PLD Does NOT Tell Us

- ❌ Available power capacity (MW) or grid connection feasibility  
- ❌ Dark fibre or carrier-grade connectivity routes  
- ❌ Commercial land / building availability or pricing  
- ❌ Site-level constraints (flood, heritage, air quality, ground conditions)  
- ❌ Whether nearby data centres accept co-location or have spare capacity  
- ❌ Operational feasibility for any specific AI infrastructure configuration

### Recommended Next Validation Steps

1. Review planning applications for the top nearby DC clusters on the relevant LPA portal.
2. Check National Grid zonal availability and NGET capacity map for this location.
3. Run postcode through Neos Networks / BT Openreach for dark fibre availability.
4. Verify commercial / industrial land availability with a property agent.
5. Record this score alongside power, fibre and commercial scores for comparative ranking.

---
"""


def format_sanitised_card(rank: int, row: pd.Series, nearby: pd.DataFrame) -> str:
    label = _s(row.get("candidate_label", f"Candidate {ALPHA[rank-1]}"))
    score = int(row.get("planning_intelligence_score", 0))
    dc_3km  = int(row.get("confirmed_dc_clusters_within_3km", 0))
    dc_5km  = int(row.get("confirmed_dc_clusters_within_5km", 0))
    dc_10km = int(row.get("confirmed_dc_clusters_within_10km", 0))

    # Sanitised nearby table: drop precise lat/lon and cluster names with exact identifiers
    san_nearby = nearby.copy() if not nearby.empty else pd.DataFrame()
    if not san_nearby.empty:
        san_nearby = san_nearby.sort_values("distance_km").head(8)
        # Replace cluster name with truncated generic label for very sensitive names
        # (for public PLD cluster names we keep them as they are public data)

    return f"""
---

## {rank}. {label}

### Planning Intelligence Score (v2)

| | |
| --- | --- |
| **Score** | {score} / 100 |
| **Label** | {_s(row.get('score_label'))} |
| **Visual** | {score_bar(score)} |

### Signal Summary

| Signal | Count (3 km) | Count (5 km) |
| --- | --- | --- |
| Confirmed DC clusters | {dc_3km} | {dc_5km} |
| Power/cooling records | {int(row.get('supporting_power_or_cooling_records_within_3km', 0))} | — |
| Telecoms/fibre records | {int(row.get('telecoms_or_fibre_records_within_3km', 0))} | — |
| Active/recent clusters | — | {int(row.get('active_or_recent_clusters_within_5km', 0))} |
| All signal records | {int(row.get('total_planning_signal_records_within_3km', 0))} | {int(row.get('total_planning_signal_records_within_5km', 0))} |

### Score Breakdown

| Component | Points |
| --- | --- |
| A — Nearest DC distance | +{int(row.get('nearest_dc_score', 0))} |
| B — DC cluster density | +{int(row.get('dc_density_1km_score', 0)) + int(row.get('dc_density_3km_score', 0)) + int(row.get('dc_density_5km_score', 0))} |
| C — Power/cooling | +{int(row.get('power_cooling_score', 0))} |
| D — Telecoms/fibre | +{int(row.get('telecoms_fibre_score', 0))} |
| E — Active clusters | +{int(row.get('active_recent_score', 0))} |
| F — Industrial context | +{int(row.get('industrial_utility_score', 0))} |
| **Total** | **{score}** |

### Interpretation

{_interpretation(row, dc_3km, dc_5km, dc_10km)}

### Data Limitations

- PLD does not provide power, fibre, commercial or grid connection data.
- Weak PLD signal does not indicate a weak site — it may reflect PLD coverage boundaries.
- These cards represent planning/development context only.

---
"""


def build_file(intro: str, cards: list[str], tail: str) -> str:
    return intro + "\n".join(cards) + "\n" + tail


def main() -> int:
    log.info("=== 16_generate_candidate_site_cards_v2.py: Site cards v2 ===")
    processed_dir = settings["paths"]["processed_dir"]
    int_dir  = root / "reports" / "phase4_real_candidates" / "internal"
    san_dir  = root / "reports" / "phase4_real_candidates" / "sanitised"
    ensure_dir(int_dir)
    ensure_dir(san_dir)

    scores_int  = load_csv(processed_dir / "candidate_site_scores_v2_internal.csv")
    scores_san  = load_csv(processed_dir / "candidate_site_scores_v2_sanitised.csv")
    detail_int  = load_csv(processed_dir / "candidate_proximity_results_v2_internal.csv")
    detail_san  = load_csv(processed_dir / "candidate_proximity_results_v2_sanitised.csv")

    if scores_int.empty:
        log.error("candidate_site_scores_v2_internal.csv missing. Run script 15 first.")
        return 1

    today = date.today().isoformat()

    # ── Internal cards ────────────────────────────────────────────────────────
    int_header = (
        f"# Internal Candidate Site Intelligence Cards (v2)\n\n"
        f"**Generated:** {today}  \n"
        f"**Classification:** INTERNAL — Do not distribute  \n"
        f"**Project:** pld_datahub_explorer Phase 4  \n\n"
        "These cards are for internal research use only. "
        "They may include candidate identifiers, coordinates and display names from the private candidate input. "
        "Do not share outside the research context.\n\n"
        "---\n\n"
    )

    sorted_int = scores_int.sort_values("planning_intelligence_score", ascending=False).reset_index(drop=True)
    int_cards  = []
    for i, (_, row) in enumerate(sorted_int.iterrows()):
        cid = str(row.get("candidate_id", ""))
        nearby = detail_int[detail_int["candidate_id"] == cid] if not detail_int.empty else pd.DataFrame()
        int_cards.append(format_internal_card(i + 1, row, nearby))

    int_tail = (
        "\n---\n\n"
        "## Data Limitations\n\n"
        "- Planning signal counts are capped at 50 records per keyword query (API limit).\n"
        "- 100 of 693 validated records carry a null sentinel coordinate and are excluded from proximity scoring.\n"
        "- Borough scan covers 13 London boroughs only.\n"
        "- Planning records describe proposals at submission time — sites may have changed.\n"
        "- PLD score ≠ site feasibility.\n\n"
        "_This document is part of the Planning London Datahub personal research project._\n"
    )

    safe_write_text(int_dir / "Internal_Candidate_Site_Intelligence_Cards_v2.md",
                    build_file(int_header, int_cards, int_tail))

    # ── Sanitised cards ───────────────────────────────────────────────────────
    san_header = (
        f"# Candidate Site Intelligence Cards (v2) — Sanitised\n\n"
        f"**Generated:** {today}  \n"
        f"**Project:** pld_datahub_explorer Phase 4  \n\n"
        "This document does not contain confidential site names, postcodes, exact coordinates, "
        "third-party organisation names, or internal identifiers. "
        "Candidate sites are labelled A, B, C in order of planning intelligence score.\n\n"
        "---\n\n"
    )

    sorted_san = scores_san.sort_values("planning_intelligence_score", ascending=False).reset_index(drop=True)
    san_cards  = []
    # sanitised scores use anonymised_candidate_id or candidate_label as identifier
    san_id_col = "anonymised_candidate_id" if "anonymised_candidate_id" in scores_san.columns else "candidate_label"
    det_id_col = "candidate_label"  # detail uses candidate_label
    for i, (_, row) in enumerate(sorted_san.iterrows()):
        clbl = str(row.get(san_id_col, f"Candidate {ALPHA[i]}"))
        # patch candidate_label for format_sanitised_card which reads candidate_label
        row = row.copy()
        row["candidate_label"] = clbl
        nearby_san = pd.DataFrame()
        if not detail_san.empty and det_id_col in detail_san.columns:
            nearby_san = detail_san[detail_san[det_id_col] == clbl]
        san_cards.append(format_sanitised_card(i + 1, row, nearby_san))

    san_tail = (
        "\n---\n\n"
        "## Limitations\n\n"
        "- PLD does not cover all London boroughs.\n"
        "- Planning records describe proposals, not built realities.\n"
        "- This score is planning/development context only — not site feasibility.\n\n"
        "_Planning London Datahub data is public GLA open data. "
        "Planning intelligence scores are derived research outputs._\n"
    )

    safe_write_text(san_dir / "Sanitised_Candidate_Site_Intelligence_Cards_v2.md",
                    build_file(san_header, san_cards, san_tail))

    print(f"\n--- Site Cards v2 ---")
    for _, r in sorted_int.iterrows():
        print(f"  {_s(r.get('candidate_id')):<14}  {_s(r.get('candidate_name'))[:38]:<38}  "
              f"Score={int(r.get('planning_intelligence_score',0)):>3}  {_s(r.get('score_label'))}")
    print(f"  Internal : {int_dir / 'Internal_Candidate_Site_Intelligence_Cards_v2.md'}")
    print(f"  Sanitised: {san_dir / 'Sanitised_Candidate_Site_Intelligence_Cards_v2.md'}")

    log.info("=== 16_generate_candidate_site_cards_v2.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
