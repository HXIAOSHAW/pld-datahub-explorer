"""
scripts/10_generate_manual_review_pack.py
------------------------------------------
Phase 2: Generate a manual review pack for the top data centre signal records.

Selects the top 20 records by signal_confidence + relevance_score,
prioritising confirmed and likely data centre categories.

Outputs:
  reports/phase2_validation/Top_20_Data_Centre_Signal_Review.md
  data/processed/top_20_manual_review_records.csv
"""

import logging
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings, get_project_root
from src.io_utils import save_csv, load_csv, safe_write_text, ensure_dir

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

CONFIDENCE_ORDER = {"High": 0, "Medium": 1, "Low": 2}
CATEGORY_ORDER = {
    "confirmed_data_centre": 0,
    "likely_data_centre": 1,
    "server_room_or_it_upgrade": 2,
    "supporting_power_or_cooling": 3,
    "telecoms_or_fibre": 4,
    "generic_industrial": 5,
    "noise_or_unclear": 6,
}

REVIEW_CHECKLIST = """\
- [ ] Is this a true hyperscale / colocation data centre project?
- [ ] Is it a small server room or internal IT upgrade instead?
- [ ] Is the site still active or has the application lapsed/been withdrawn?
- [ ] Is the planning decision (approved/refused) relevant to deployment feasibility?
- [ ] Does the record indicate power, cooling, or fibre constraints worth noting?
- [ ] Is this site within a known or emerging data centre cluster?
- [ ] Should this become a reference case for Orion site selection?
- [ ] Notes:"""


def _safe_str(val, max_len: int = 400) -> str:
    if val is None or (isinstance(val, float)):
        return "—"
    s = str(val).strip().replace("|", "\\|")
    return s[:max_len] + "…" if len(s) > max_len else s


def select_top_records(df: pd.DataFrame, n: int = 20) -> pd.DataFrame:
    """
    Sort by: category priority → confidence priority → relevance_score descending.
    Focus on confirmed + likely data centres first.
    """
    df = df.copy()
    df["_cat_order"] = df["signal_category"].map(CATEGORY_ORDER).fillna(99)
    df["_conf_order"] = df["signal_confidence"].map(CONFIDENCE_ORDER).fillna(99)
    df["relevance_score"] = pd.to_numeric(df.get("relevance_score", 0), errors="coerce").fillna(0)
    df = df.sort_values(["_cat_order", "_conf_order", "relevance_score"], ascending=[True, True, False])
    return df.head(n).drop(columns=["_cat_order", "_conf_order"], errors="ignore")


def format_record_section(rank: int, row: pd.Series) -> str:
    """Format one record as a markdown review section."""
    site = _safe_str(row.get("site_name"))
    borough = _safe_str(row.get("lpa_name") or row.get("borough"))
    app_no = _safe_str(row.get("lpa_app_no"))
    desc = _safe_str(row.get("description"), max_len=500)
    decision = _safe_str(row.get("decision"))
    status = _safe_str(row.get("status"))
    valid_date = _safe_str(row.get("valid_date"))
    decision_date = _safe_str(row.get("decision_date"))
    postcode = _safe_str(row.get("postcode"))
    url = row.get("url_planning_app")
    url_str = f"[View application]({url})" if url and not isinstance(url, float) and str(url).startswith("http") else "Not available"
    category = _safe_str(row.get("signal_category"))
    confidence = _safe_str(row.get("signal_confidence"))
    reason = _safe_str(row.get("reason_for_classification"))
    score = row.get("relevance_score", "—")
    lat = row.get("centroid_lat")
    lon = row.get("centroid_lon")
    coords = f"{lat:.5f}, {lon:.5f}" if lat and not isinstance(lat, float.__class__) and str(lat) != "nan" else "See postcode"
    geo_ready = _safe_str(row.get("geospatial_readiness"))

    return f"""
### {rank}. {site} — {borough}

| Field | Value |
| --- | --- |
| **Application No** | {app_no} |
| **Borough / LPA** | {borough} |
| **Valid Date** | {valid_date} |
| **Decision Date** | {decision_date} |
| **Decision** | {decision} |
| **Status** | {status} |
| **Postcode** | {postcode} |
| **Coordinates** | {coords} |
| **Geospatial Readiness** | {geo_ready} |
| **Application Link** | {url_str} |

**Signal Classification:** `{category}` — Confidence: `{confidence}` — Score: {score}

**Reason:** {reason}

**Description:**
> {desc}

**Manual Review Checklist:**

{REVIEW_CHECKLIST}

---
"""


def build_review_pack(top_df: pd.DataFrame) -> str:
    from datetime import date
    today = date.today().isoformat()

    lines = [
        "# Top 20 Data Centre Signal Records — Manual Review Pack",
        "",
        f"**Generated:** {today}  ",
        f"**Project:** pld_datahub_explorer — Phase 2 Validation  ",
        f"**Classification:** Personal research / Orion-adjacent  ",
        "",
        "## Purpose",
        "",
        "This pack presents the top 20 planning records most likely to represent real data centre "
        "or critical AI infrastructure planning activity, ranked by signal category and confidence.",
        "",
        "These records should be manually reviewed before treating any as confirmed site intelligence. "
        "Planning applications describe intent at time of submission; outcomes, site conditions, and "
        "commercial availability require independent verification.",
        "",
        "## How to Use This Pack",
        "",
        "1. Read each record's description and decision outcome.",
        "2. Use the application number to look up the full record on the LPA portal or Planning Portal.",
        "3. Complete the checklist for each record.",
        "4. Flag records worth tracking as future Orion reference cases.",
        "",
        "## Signal Categories in This Pack",
        "",
        "| Category | Meaning |",
        "| --- | --- |",
        "| `confirmed_data_centre` | Explicit 'data centre' or 'data centre campus' in description or site name |",
        "| `likely_data_centre` | Multiple strong infrastructure signals (server + cooling + generator + industrial) |",
        "| `server_room_or_it_upgrade` | Server room in office/banking/institutional context — smaller scale |",
        "| `supporting_power_or_cooling` | Substation, generator, energy centre as primary subject |",
        "",
        "---",
        "",
        "## Records",
    ]

    for i, (_, row) in enumerate(top_df.iterrows(), start=1):
        lines.append(format_record_section(i, row))

    lines += [
        "## Summary",
        "",
        f"Total records in this pack: {len(top_df)}",
        "",
        "| Signal Category | Count |",
        "| --- | --- |",
    ]
    for cat, cnt in top_df["signal_category"].value_counts().items():
        lines.append(f"| `{cat}` | {cnt} |")

    lines += [
        "",
        "---",
        "_This review pack is part of the Planning London Datahub Phase 2 validation. "
        "It is personal exploratory research and does not constitute site feasibility analysis._",
    ]

    return "\n".join(lines)


def main() -> int:
    log.info("=== 10_generate_manual_review_pack.py: Manual review pack ===")
    processed_dir = settings["paths"]["processed_dir"]
    phase2_dir = root / "reports" / "phase2_validation"
    ensure_dir(phase2_dir)

    validated = load_csv(processed_dir / "validated_signal_records.csv")
    geo = load_csv(processed_dir / "pld_geospatial_ready_records.csv")

    if validated.empty:
        log.error("validated_signal_records.csv not found. Run script 07 first.")
        return 1

    # Merge geospatial fields into validated if available
    if not geo.empty and "id" in geo.columns and "id" in validated.columns:
        geo_cols = ["id", "site_address", "geospatial_readiness"]
        geo_merge = geo[[c for c in geo_cols if c in geo.columns]].drop_duplicates("id")
        validated = validated.merge(geo_merge, on="id", how="left")

    top_df = select_top_records(validated, n=20)

    # Save CSV
    csv_out = save_csv(top_df, processed_dir / "top_20_manual_review_records.csv")
    log.info(f"top_20_manual_review_records.csv: {len(top_df)} rows")

    # Build and save markdown
    report_text = build_review_pack(top_df)
    md_out = safe_write_text(phase2_dir / "Top_20_Data_Centre_Signal_Review.md", report_text)
    log.info(f"Review pack: {md_out}")

    print(f"\n--- Manual Review Pack ---")
    print(f"  Records selected: {len(top_df)}")
    print(f"  Categories:")
    for cat, cnt in top_df["signal_category"].value_counts().items():
        print(f"    {cat:<35} {cnt}")
    print(f"  CSV : {csv_out}")
    print(f"  MD  : {md_out}")

    log.info("=== 10_generate_manual_review_pack.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
