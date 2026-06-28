"""
scripts/19_generate_phase4_report.py
--------------------------------------
Generate Phase 4 internal and sanitised reports.

Internal  → reports/phase4_real_candidates/internal/Internal_PLD_Phase4_Real_Candidate_Report.md
Sanitised → reports/phase4_real_candidates/sanitised/Sanitised_PLD_Phase4_Real_Candidate_Report.md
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


def _md_table(df: pd.DataFrame, cols: list | None = None, max_rows: int = 20) -> str:
    if df is None or df.empty:
        return "_No data._\n"
    if cols:
        df = df[[c for c in cols if c in df.columns]].copy()
    df = df.head(max_rows).fillna("")
    lines = [
        "| " + " | ".join(str(c) for c in df.columns) + " |",
        "| " + " | ".join("---" for _ in df.columns) + " |",
    ]
    for _, row in df.iterrows():
        cells = [str(v).replace("|", "\\|").replace("\n", " ")[:100] for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def build_internal(
    scores: pd.DataFrame,
    detail: pd.DataFrame,
    clusters: pd.DataFrame,
    used_private: bool,
) -> str:
    today = date.today().isoformat()
    s: list[str] = []

    s.append(
        f"# Internal PLD Phase 4: Real Candidate Report\n\n"
        f"**Generated:** {today}  \n"
        f"**Classification:** INTERNAL — Do not distribute  \n"
        f"**Project:** pld_datahub_explorer Phase 4\n\n"
        f"---\n"
    )

    # 1. Executive summary
    n_cands = len(scores)
    score_min = int(scores["planning_intelligence_score"].min()) if not scores.empty else 0
    score_max = int(scores["planning_intelligence_score"].max()) if not scores.empty else 0
    top_row   = scores.sort_values("planning_intelligence_score", ascending=False).iloc[0] if not scores.empty else None

    s.append(f"## 1. Executive Summary\n\n")
    if used_private:
        s.append("This report uses real internal Orion candidate sites from `data/private/orion_candidate_sites.csv`.\n\n")
    else:
        s.append(
            "No real internal candidates were found. This report uses the public Phase 3 test coordinates "
            "(`data/input/candidate_sites.csv`). To use real candidates, populate "
            "`data/private/orion_candidate_sites.csv` using the template schema.\n\n"
        )

    s.append(
        f"Scoring v2 processed **{n_cands} candidates**, producing scores ranging from "
        f"**{score_min} to {score_max}** out of 100.\n\n"
    )
    if top_row is not None:
        s.append(
            f"**Top-ranked candidate:** {top_row.get('candidate_name', '—')} "
            f"({top_row.get('candidate_id', '—')}) — "
            f"**{int(top_row.get('planning_intelligence_score', 0))}/100** "
            f"({top_row.get('score_label', '—')}).\n\n"
        )

    # 2. Why v2 was needed
    s.append(
        "## 2. Why Scoring v2 Was Needed\n\n"
        "Phase 3 scoring used binary presence/absence checks within fixed distance bands. "
        "All three test candidates scored **70/100** — identical scores despite measurably "
        "different proximity to confirmed data centre clusters.\n\n"
        "The specific failure modes were:\n\n"
        "- A candidate 0.56 km from 10 DC clusters scored the same as one 2.51 km from 3 clusters\n"
        "- Supporting infrastructure was counted once regardless of density\n"
        "- The 70-point ceiling was easily triggered by any urban London coordinate\n\n"
        "**v2 changes:**\n\n"
        "| Component | v1 | v2 |\n"
        "| --- | --- | --- |\n"
        "| Nearest DC | +30 if within 3km | 5-tier graduated: +25/+18/+10/+5/+0 |\n"
        "| DC density | Not measured | +4 per cluster ≤1km, +2 ≤3km, +1 ≤5km (each capped) |\n"
        "| Power/cooling | +15 if any present | +2 per record, capped at +15 |\n"
        "| Telecoms | +10 if any present | +2 per record, capped at +10 |\n"
        "| Active clusters | +10 if any | +2 per cluster, capped at +15 |\n"
        "| Industrial | +5 if any | +1 per record, capped at +10 |\n"
        "| Score cap | 100 | 100 |\n\n"
        "The new model still caps at 100 but only a site with multiple DC clusters within 1km "
        "**and** dense infrastructure signals can reach the 85+ Very Strong band.\n"
    )

    # 3. Candidate input handling
    input_mode_note = (
        "**Private Orion candidates used: YES** — `data/private/orion_candidate_sites.csv`"
        if used_private else
        "**Private Orion candidates used: NO** — test candidates loaded from `data/input/candidate_sites.csv`"
    )
    s.append(
        "## 3. Internal Candidate Input Handling\n\n"
        f"{input_mode_note}\n\n"
        "**Input priority (strict two-path):**\n\n"
        "1. `data/private/orion_candidate_sites.csv` — real internal candidates (private mode)\n"
        "2. `data/input/candidate_sites.csv` — public Phase 3 test coordinates (fallback)\n\n"
        "**Template files are documentation only:**  \n"
        "`data/private/orion_candidate_sites.template.csv` is never loaded as live input. "
        "It serves as a schema reference for populating the real private CSV.\n\n"
        "`data/private/` is excluded from git via `.gitignore`. "
        "Only `.gitkeep` and `.template.csv` are committed.\n"
    )

    # 4. Scoring v2 method
    s.append(
        "## 4. Scoring v2 Method\n\n"
        "| Component | Rule | Cap |\n"
        "| --- | --- | --- |\n"
        "| A. Nearest DC ≤1km | +25 | — |\n"
        "| A. Nearest DC 1–3km | +18 | — |\n"
        "| A. Nearest DC 3–5km | +10 | — |\n"
        "| A. Nearest DC 5–10km | +5 | — |\n"
        "| A. Nearest DC >10km | +0 | — |\n"
        "| B1. DC density ≤1km | +4 per cluster | +20 |\n"
        "| B2. DC density ≤3km | +2 per cluster | +20 |\n"
        "| B3. DC density ≤5km | +1 per cluster | +10 |\n"
        "| C. Power/cooling ≤3km | +2 per record | +15 |\n"
        "| D. Telecoms/fibre ≤3km | +2 per record | +10 |\n"
        "| E. Active clusters ≤5km | +2 per cluster | +15 |\n"
        "| F. Industrial ≤3km | +1 per record | +10 |\n"
        "| **Total** | | **100 (cap)** |\n\n"
        "**Score bands:**\n\n"
        "| Range | Label |\n| --- | --- |\n"
        "| 85–100 | Very strong |\n| 65–84 | Strong |\n| 40–64 | Moderate |\n"
        "| 15–39 | Weak |\n| 0–14 | Minimal |\n"
    )

    # 5. Candidate comparison
    s.append("## 5. Candidate Comparison\n\n")
    if not scores.empty:
        s.append(_md_table(
            scores.sort_values("planning_intelligence_score", ascending=False),
            cols=[
                "candidate_name", "candidate_id", "region",
                "planning_intelligence_score", "score_label",
                "nearest_confirmed_dc_cluster", "nearest_confirmed_dc_distance_km",
                "confirmed_dc_clusters_within_1km", "confirmed_dc_clusters_within_3km",
                "nearest_dc_score", "dc_density_1km_score", "dc_density_3km_score",
            ]
        ))

    # 6. PLD coverage warnings
    s.append("## 6. PLD Coverage Warnings\n\n")
    warn_col = "pld_coverage_warning" if "pld_coverage_warning" in scores.columns else "coverage_warning"
    warned = scores[scores.get(warn_col, pd.Series(dtype=str)).notna() &
                    (scores.get(warn_col, pd.Series(dtype=str)) != "")] if not scores.empty else pd.DataFrame()
    if warned.empty:
        s.append(
            "No PLD coverage warnings for the current candidate set. "
            "All candidates are within the PLD analysis context (Greater London, nearby clusters).\n\n"
        )
    else:
        for _, r in warned.iterrows():
            name = r.get("candidate_name", r.get("anonymised_candidate_id", "—"))
            status = r.get("pld_coverage_status", "")
            warning = r.get(warn_col, "")
            s.append(f"- **{name}** `[{status}]`: {warning}\n")
        s.append("\n")

    # 7. Map outputs
    s.append(
        "## 7. Map Visualisation Outputs\n\n"
        "| Map | Path | Contents |\n"
        "| --- | --- | --- |\n"
        "| Internal | `reports/phase4_real_candidates/internal/PLD_Internal_Candidate_Proximity_Map.html` "
        "| Exact candidate locations, named clusters, 1/3/5 km rings |\n"
        "| Sanitised | `reports/phase4_real_candidates/sanitised/PLD_Sanitised_Candidate_Proximity_Map.html` "
        "| Jittered Candidate A/B/C markers, no rings, no exact coordinates |\n\n"
        "Open locally in any browser. No internet connection required.\n"
    )

    # 8. Orion use
    s.append(
        "## 8. How This Supports Orion-Style Site Selection\n\n"
        "| Layer | Status |\n"
        "| --- | --- |\n"
        "| PLD planning context score | ✅ Built (scoring v2) |\n"
        "| Site cluster map | ✅ 472 clusters with coordinates |\n"
        "| Internal candidate pipeline | ✅ Private input → sanitised output |\n"
        "| Map visualisation | ✅ Internal + sanitised HTML |\n"
        "| Power infrastructure data | ❌ Not yet (Phase 5) |\n"
        "| Fibre availability data | ❌ Not yet (Phase 5) |\n"
        "| Commercial availability | ❌ Not yet (Phase 5) |\n\n"
        "The PLD scoring module (`scripts/15_...`) can be called as a function with any "
        "lat/lon input, making it suitable for wrapping as a microservice or integrating "
        "into a site-selection scoring pipeline.\n"
    )

    # 9. Limitations
    s.append(
        "## 9. Limitations\n\n"
        "- API query limit: 50 records per keyword query per borough. Full PLD dataset is larger.\n"
        "- 100 of 693 records carry null sentinel coordinates and are excluded from proximity scoring.\n"
        "- 13-borough sample: significant DC activity outside (e.g. Slough, Park Royal, Cambridge) is not captured.\n"
        "- Planning records describe proposals. Sites may have been built, modified or cancelled.\n"
        "- PLD score ≠ site feasibility. Power, fibre, commercial and grid data are required separately.\n"
        "- Sanitised map uses coordinate jitter — exact ring radii would triangulate the true location.\n"
    )

    # 10. Recommended next steps
    s.append(
        "## 10. Recommended Next Steps\n\n"
        "| Priority | Action |\n"
        "| --- | --- |\n"
        "| 1 — High | Add real candidate postcodes and re-run Phase 4 pipeline |\n"
        "| 2 — High | Full PLD pagination (remove 50-record cap) |\n"
        "| 3 — Medium | Add National Grid NGET zone/capacity overlay |\n"
        "| 4 — Medium | Add Neos / Openreach fibre availability results |\n"
        "| 5 — Low | Build composite scorecard (PLD + power + fibre + commercial) |\n"
        "| 6 — Low | Package sanitised map + scorecard as portfolio demo asset |\n"
        "| 7 — Conditional | Propose Orion integration only after evidence review |\n"
    )

    return "\n".join(s)


def build_sanitised(scores: pd.DataFrame, detail: pd.DataFrame) -> str:
    today = date.today().isoformat()
    s: list[str] = []

    id_col   = "anonymised_candidate_id" if "anonymised_candidate_id" in scores.columns else "candidate_label"
    warn_col = "pld_coverage_warning" if "pld_coverage_warning" in scores.columns else "coverage_warning"
    stat_col = "pld_coverage_status"

    sorted_s = scores.sort_values("planning_intelligence_score", ascending=False).reset_index(drop=True)
    score_min = int(sorted_s["planning_intelligence_score"].min()) if not sorted_s.empty else 0
    score_max = int(sorted_s["planning_intelligence_score"].max()) if not sorted_s.empty else 0

    s.append(
        f"# PLD Phase 4: Candidate Site Planning Intelligence Report (Sanitised)\n\n"
        f"**Generated:** {today}  \n"
        f"**Project:** pld_datahub_explorer Phase 4  \n\n"
        "This document does not contain confidential site names, postcodes, exact coordinates, "
        "third-party organisation names, or internal identifiers. "
        "Candidate sites are labelled Candidate A, B, C in order of planning intelligence score.\n\n"
        "**Candidate input mode:** Test / public candidates (data/input/candidate_sites.csv). "
        "Template files are not treated as real candidate data.\n\n"
        "---\n"
    )

    s.append(
        "## Summary\n\n"
        f"Planning intelligence scoring v2 was applied to **{len(sorted_s)} candidate sites** "
        f"using Planning London Datahub records, producing scores ranging from "
        f"**{score_min} to {score_max}** / 100.\n\n"
        "**PLD planning intelligence score is a planning/development context indicator only. "
        "It does not assess power capacity, fibre availability, commercial availability, "
        "or operational feasibility.**\n\n"
        "| Candidate | Score | Label | PLD Coverage |\n| --- | --- | --- | --- |\n"
    )
    for i, (_, r) in enumerate(sorted_s.iterrows()):
        lbl   = r.get(id_col, f"Candidate {ALPHA[i]}")
        cstat = r.get(stat_col, "—")
        s.append(f"| {lbl} | {int(r['planning_intelligence_score'])} | {r.get('score_label','—')} | {cstat} |\n")

    s.append("\n")

    for i, (_, r) in enumerate(sorted_s.iterrows()):
        lbl   = r.get(id_col, f"Candidate {ALPHA[i]}")
        score = int(r["planning_intelligence_score"])
        cov   = str(r.get(warn_col, ""))
        s.append(
            f"## {lbl}\n\n"
            f"**Score:** {score}/100 — {r.get('score_label','—')}\n\n"
            f"| Signal | 3 km | 5 km |\n| --- | --- | --- |\n"
            f"| Confirmed DC clusters | {int(r.get('confirmed_dc_clusters_within_3km',0))} | {int(r.get('confirmed_dc_clusters_within_5km',0))} |\n"
            f"| Power/cooling records | {int(r.get('supporting_power_or_cooling_records_within_3km',0))} | — |\n"
            f"| Telecoms/fibre records | {int(r.get('telecoms_or_fibre_records_within_3km',0))} | — |\n\n"
        )
        if cov:
            s.append(f"> **PLD Coverage Note:** {cov}\n\n")

    s.append(
        "---\n\n"
        "## Scoring Method (v2)\n\n"
        "Scores use haversine distance to PLD planning clusters. "
        "Key components: nearest DC distance (graduated), DC cluster density per band, "
        "supporting power/cooling, telecoms/fibre, active/recent signals. "
        "Total capped at 100.\n\n"
        "**Strong PLD signal indicates planning precedent and infrastructure investment activity nearby. "
        "Weak PLD signal may mean the candidate is outside the 13-borough PLD sample, "
        "not that the site is unsuitable.**\n\n"
        "---\n\n"
        "_Planning London Datahub data is public GLA open data. "
        "Planning intelligence scores are derived research outputs._\n"
    )

    return "\n".join(s)


def main() -> int:
    log.info("=== 19_generate_phase4_report.py: Phase 4 reports ===")
    processed_dir = settings["paths"]["processed_dir"]
    int_dir  = root / "reports" / "phase4_real_candidates" / "internal"
    san_dir  = root / "reports" / "phase4_real_candidates" / "sanitised"
    ensure_dir(int_dir)
    ensure_dir(san_dir)

    scores_int  = load_csv(processed_dir / "candidate_site_scores_v2_internal.csv")
    scores_san  = load_csv(processed_dir / "candidate_site_scores_v2_sanitised.csv")
    detail_int  = load_csv(processed_dir / "candidate_proximity_results_v2_internal.csv")
    clusters    = load_csv(processed_dir / "pld_site_clusters.csv")

    # Was private input used?
    private_csv  = root / "data" / "private" / "orion_candidate_sites.csv"
    private_tmpl = root / "data" / "private" / "orion_candidate_sites.template.csv"
    used_private = (
        (private_csv.exists() or private_tmpl.exists()) and
        not (root / "data" / "input" / "candidate_sites.csv").exists() is False
    )
    # More reliable: check if any candidate_id starts with ORION_
    if not scores_int.empty and "candidate_id" in scores_int.columns:
        used_private = bool(scores_int["candidate_id"].astype(str).str.startswith("ORION_").any())

    int_report = build_internal(scores_int, detail_int, clusters, used_private)
    san_report = build_sanitised(scores_san, pd.DataFrame())

    int_out = safe_write_text(int_dir / "Internal_PLD_Phase4_Real_Candidate_Report.md", int_report)
    san_out = safe_write_text(san_dir / "Sanitised_PLD_Phase4_Real_Candidate_Report.md", san_report)

    print(f"\n--- Phase 4 Reports ---")
    print(f"  Internal : {int_out}")
    print(f"  Sanitised: {san_out}")

    log.info("=== 19_generate_phase4_report.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
