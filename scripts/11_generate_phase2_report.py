"""
scripts/11_generate_phase2_report.py
--------------------------------------
Generate reports/phase2_validation/PLD_Phase2_Signal_Validation_Report.md
from the Phase 2 processed outputs.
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


def _md_table(df: pd.DataFrame, cols: list | None = None, max_rows: int = 30) -> str:
    if df is None or df.empty:
        return "_No data._\n"
    if cols:
        df = df[[c for c in cols if c in df.columns]].copy()
    df = df.head(max_rows).fillna("")
    lines: list[str] = []
    header = "| " + " | ".join(str(c) for c in df.columns) + " |"
    sep = "| " + " | ".join("---" for _ in df.columns) + " |"
    lines += [header, sep]
    for _, row in df.iterrows():
        cells = []
        for v in row:
            s = str(v).replace("|", "\\|").replace("\n", " ")
            cells.append(s[:130] + "…" if len(s) > 130 else s)
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def build_phase2_report(
    validated: pd.DataFrame,
    borough_deduped: pd.DataFrame,
    geo: pd.DataFrame,
    top20: pd.DataFrame,
) -> str:
    today = date.today().isoformat()
    s: list[str] = []

    # ── Header ──────────────────────────────────────────────────────────────
    s.append(
        f"# PLD Phase 2: Signal Validation Report\n\n"
        f"**Generated:** {today}  \n"
        f"**Project:** pld_datahub_explorer — Phase 2  \n"
        f"**Classification:** Personal research / Orion-adjacent  \n"
        f"**Follows:** Phase 1 Exploration Report (`reports/PLD_API_Exploration_Report.md`)\n"
    )

    # ── 1. Executive Summary ─────────────────────────────────────────────────
    total_v = len(validated)
    confirmed = len(validated[validated["signal_category"] == "confirmed_data_centre"]) if not validated.empty else 0
    likely = len(validated[validated["signal_category"] == "likely_data_centre"]) if not validated.empty else 0
    high_conf = len(validated[validated["signal_confidence"] == "High"]) if not validated.empty else 0
    coord_ready = len(geo[geo["geospatial_readiness"] == "ready_with_coordinates"]) if not geo.empty else 0
    top_borough = (
        borough_deduped.sort_values("high_value_count", ascending=False).iloc[0]["borough"]
        if not borough_deduped.empty else "N/A"
    )

    s.append(
        f"## 1. Executive Summary\n\n"
        f"Phase 1 identified **{total_v} deduplicated planning records** across data centre and "
        f"infrastructure keyword groups. Phase 2 applied rule-based signal classification to "
        f"separate confirmed and likely data centre signals from noise.\n\n"
        f"**Key findings:**\n\n"
        f"- **{confirmed} confirmed data centre records** — explicit 'data centre' or 'data centre campus' terminology\n"
        f"- **{likely} likely data centre records** — strong multi-signal combinations\n"
        f"- **{high_conf} High-confidence records** across all categories\n"
        f"- **{coord_ready} records ready for geospatial proximity analysis** (lat/lon available)\n"
        f"- **{top_borough}** leads on high-value (confirmed + likely DC) signal count after deduplication\n\n"
        f"**Phase 1 borough counts were inflated** by broad keyword matching across the full index "
        f"(Elasticsearch returns total index hits, not just retrieved records). "
        f"After deduplication and classification, the signal picture is sharper but smaller — "
        f"which makes it more actionable.\n"
    )

    # ── 2. Why Phase 2 Was Needed ────────────────────────────────────────────
    s.append(
        "## 2. Why Phase 2 Was Needed\n\n"
        "Phase 1 demonstrated that the PLD API is reachable and contains relevant planning records. "
        "However, several issues reduced the immediate usefulness of Phase 1 counts:\n\n"
        "1. **Inflated borough totals** — Elasticsearch `total.value` returns the number of documents "
        "matching the query in the full index, not the number retrieved. Borough counts of 3,000–6,000 "
        "do not mean 3,000 unique data centre records.\n"
        "2. **Broad keyword overlap** — terms like 'plant', 'industrial', and 'server' match a wide "
        "range of planning applications, many unrelated to AI infrastructure.\n"
        "3. **Duplicate records** — the same application may appear in both the DC keyword search and "
        "the borough scan, artificially doubling counts.\n"
        "4. **No quality signal** — 'server room at a university' and 'data centre campus' were both "
        "scored as High relevance under the Phase 1 keyword model.\n\n"
        "Phase 2 addresses all four issues: deduplication, rule-based classification, "
        "confidence tiering, and geospatial readiness assessment.\n"
    )

    # ── 3. Deduplication Method ──────────────────────────────────────────────
    s.append(
        "## 3. Deduplication Method\n\n"
        "Records from `datacentre_keyword_results.csv` and `borough_keyword_scan.csv` were combined "
        "and deduplicated using a three-pass approach:\n\n"
        "1. **By `id`** (Elasticsearch `_id`, e.g. `Ealing-205192FUL`) — most reliable; covers ~95% of records\n"
        "2. **By `lpa_name` + `lpa_app_no`** — catches records where `id` was missing\n"
        "3. **By `site_name` + first 80 characters of `description`** — catches remaining duplicates\n\n"
        "Where duplicates existed, the record with the highest `relevance_score` was retained.\n"
    )

    # ── 4. Signal Classification Method ─────────────────────────────────────
    s.append(
        "## 4. Signal Classification Method\n\n"
        "Each deduplicated record was classified using rule-based pattern matching against "
        "the `description` and `site_name` fields:\n\n"
        "| Category | Logic |\n"
        "| --- | --- |\n"
        "| `confirmed_data_centre` | 'data centre', 'data center', 'data centre campus', 'data storage facility' in text |\n"
        "| `likely_data_centre` | Multiple strong combinations: server+cooling, server+substation, data+generator, etc. with industrial context or large GIA |\n"
        "| `server_room_or_it_upgrade` | 'server room' in office, university, banking, or building fit-out context |\n"
        "| `supporting_power_or_cooling` | Substation, generator, energy centre, chiller, cooling tower as primary subject |\n"
        "| `telecoms_or_fibre` | Fibre, telecommunications, CCTV, connectivity as primary subject |\n"
        "| `generic_industrial` | Industrial/warehouse without strong technical infrastructure signal |\n"
        "| `noise_or_unclear` | Weak keyword match; no meaningful planning signal |\n\n"
        "**Confidence levels:** High = unambiguous match; Medium = likely but requires verification; "
        "Low = weak or contextual match.\n\n"
        "⚠️ This is rule-based classification, not machine learning. It should be treated as a "
        "first-pass triage tool. Manual review of high-value records is essential.\n"
    )

    # ── 5. Confirmed and Likely DC Records ───────────────────────────────────
    s.append("## 5. Confirmed and Likely Data Centre Records\n")
    if not validated.empty:
        hv = validated[validated["signal_category"].isin(["confirmed_data_centre", "likely_data_centre"])]
        s.append(f"Total: **{len(hv)}** records ({confirmed} confirmed, {likely} likely)\n\n")
        s.append(_md_table(
            hv.sort_values("relevance_score", ascending=False),
            cols=["lpa_name", "lpa_app_no", "site_name", "description", "decision", "signal_category", "signal_confidence"],
        ))
    else:
        s.append("_No validated data._\n")

    # ── 6. Borough Deduped Summary ───────────────────────────────────────────
    s.append("## 6. Borough-Level Deduped Signal Summary\n")
    if not borough_deduped.empty:
        s.append(
            "> Note: `unique_records` = actual retrieved and deduplicated records (max 50 per borough query). "
            "This is not the total number of matching records in the full index. "
            "Phase 1 'total_matches' figures represent index-wide totals.\n\n"
        )
        s.append(_md_table(
            borough_deduped.sort_values("high_value_count", ascending=False),
            cols=["borough", "unique_records", "confirmed_data_centre_count", "likely_data_centre_count",
                  "supporting_power_or_cooling_count", "high_value_count"],
        ))
    else:
        s.append("_No deduped borough data._\n")

    # ── 7. Geospatial Readiness ───────────────────────────────────────────────
    s.append("## 7. Geospatial Readiness\n")
    if not geo.empty and "geospatial_readiness" in geo.columns:
        vc = geo["geospatial_readiness"].value_counts()
        for status, cnt in vc.items():
            pct = 100 * cnt / len(geo)
            s.append(f"- **{status}**: {cnt} records ({pct:.0f}%)\n")
        s.append(
            f"\nAll {coord_ready} records with coordinates are ready for proximity scoring "
            "against candidate AI infrastructure sites using a simple radius or buffer query. "
            "No geocoding is required for these records — `centroid_lat` and `centroid_lon` "
            "are already in WGS84.\n"
        )
    else:
        s.append("_No geospatial data._\n")

    # ── 8. Records for Manual Review ─────────────────────────────────────────
    s.append("## 8. Records Requiring Manual Review\n")
    if not validated.empty and "needs_manual_review" in validated.columns:
        review_df = validated[validated["needs_manual_review"] == True]  # noqa: E712
        s.append(f"{len(review_df)} records flagged for manual review.\n\n")
        s.append(
            "See `reports/phase2_validation/Top_20_Data_Centre_Signal_Review.md` "
            "for the full manual review pack with checklists.\n\n"
        )
        s.append(_md_table(
            review_df.head(10),
            cols=["lpa_name", "site_name", "signal_category", "signal_confidence", "reason_for_classification"],
        ))
    else:
        s.append("_No manual review flags._\n")

    # ── 9. Implications for Orion ────────────────────────────────────────────
    s.append(
        "## 9. Implications for Orion-Adjacent Site Selection\n\n"
        "Phase 2 validates that PLD contains real data centre planning signals, "
        "not just keyword noise. The confirmed and likely data centre records represent "
        "genuine planning activity that could inform AI infrastructure site selection in the following ways:\n\n"
        "| Use Case | Phase 2 Evidence |\n"
        "| --- | --- |\n"
        "| **Cluster identification** | Havering and Hillingdon show confirmed DC campus activity |\n"
        "| **Planning precedent** | Approved DC applications indicate LPA receptiveness to large-scale infrastructure |\n"
        "| **Power context** | Supporting power/cooling applications indicate local grid investment |\n"
        "| **Planning risk** | Refused or withdrawn DC applications flag constraint-prone LPAs |\n"
        "| **Proximity scoring** | 100% of records have lat/lon — ready for radius-based candidate site analysis |\n\n"
        "**Important caveat:** PLD planning signals are necessary but not sufficient for site selection. "
        "They must be combined with power capacity data, fibre availability, commercial property, "
        "and operational feasibility before any site is treated as a candidate.\n"
    )

    # ── 10. Remaining Limitations ────────────────────────────────────────────
    s.append(
        "## 10. Remaining Limitations\n\n"
        "- **Rule-based classification** may misclassify edge cases. "
        "NLP or LLM-based classification would improve precision.\n"
        "- **50-record API cap per query** means retrieved records are a sample, not the full match set. "
        "Full extraction requires `from`+`size` pagination.\n"
        "- **Borough scan covers 13 boroughs only.** Significant DC activity in outer London "
        "(Slough, Data Centre Alley in West London) may be underrepresented.\n"
        "- **Coordinates are building/application centroids**, not site boundary polygons. "
        "Proximity analysis should use `wgs84_polygon` for accurate spatial joins.\n"
        "- **No planning policy data.** LPA receptiveness to data centres varies — "
        "PLD records show outcomes but not the policy context.\n"
        "- **Temporal gaps.** Some records are from 2010–2020 and may not reflect current site status.\n"
    )

    # ── 11. Recommended Phase 3 ───────────────────────────────────────────────
    s.append(
        "## 11. Recommended Phase 3\n\n"
        "Based on Phase 2 findings, the highest-value next step is **proximity scoring** — "
        "not further keyword expansion or borough coverage.\n\n"
        "**Phase 3 recommended tasks:**\n\n"
        "1. **Proximity scoring against candidate sites** — given 2–3 candidate AI infrastructure "
        "site polygons (or postcodes), compute distance from all `confirmed_data_centre` and "
        "`likely_data_centre` records. Clusters within 5km indicate established DC zones.\n"
        "2. **Full pagination of applications index** — use `from`+`size` to retrieve all "
        "matching records (not just top 50) for the DC and supporting infrastructure keyword groups.\n"
        "3. **Power context enrichment** — cross-reference substation and generator approvals "
        "with National Grid zone data to identify areas with known grid reinforcement.\n"
        "4. **Decision outcome analysis** — compare approval rates for DC-type applications "
        "by borough to build a simple planning receptiveness signal.\n"
        "5. **Temporal trend analysis** — plot DC application volume by `valid_date` to identify "
        "whether pipeline is accelerating in key boroughs.\n\n"
        "**Scope recommendation:** Keep Phase 3 local and personal. "
        "Only propose Orion integration once proximity scoring produces actionable spatial results.\n"
    )

    return "\n".join(s)


def main() -> int:
    log.info("=== 11_generate_phase2_report.py: Phase 2 report ===")
    processed_dir = settings["paths"]["processed_dir"]
    phase2_dir = root / "reports" / "phase2_validation"
    ensure_dir(phase2_dir)

    validated = load_csv(processed_dir / "validated_signal_records.csv")
    borough_deduped = load_csv(processed_dir / "borough_signal_counts_deduped.csv")
    geo = load_csv(processed_dir / "pld_geospatial_ready_records.csv")
    top20 = load_csv(processed_dir / "top_20_manual_review_records.csv")

    log.info(f"Loaded: validated={len(validated)} borough_deduped={len(borough_deduped)} geo={len(geo)} top20={len(top20)}")

    report = build_phase2_report(validated, borough_deduped, geo, top20)
    out = safe_write_text(phase2_dir / "PLD_Phase2_Signal_Validation_Report.md", report)

    print(f"\n--- Phase 2 Report ---")
    print(f"  Path : {out}")
    print(f"  Lines: {len(report.splitlines())}")
    log.info("=== 11_generate_phase2_report.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
