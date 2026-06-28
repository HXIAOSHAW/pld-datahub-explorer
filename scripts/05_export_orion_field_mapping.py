"""
05_export_orion_field_mapping.py
---------------------------------
Read outputs from previous scripts and generate:
  reports/PLD_API_Exploration_Report.md

Sections:
  1. Executive Summary
  2. Why This Data Source Matters
  3. API Connectivity Status
  4. Available Indices Tested
  5. Key Fields Found in Applications
  6. Data Centre and Infrastructure Keyword Findings
  7. Borough-Level Signal Summary
  8. Potential AI Infrastructure and Orion-Adjacent Use Cases
  9. Limitations and Data Quality Issues
  10. Recommended Next Steps
"""

import json
import logging
import sys
from datetime import date
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.config import get_api_config  # noqa: E402

load_dotenv()

_cfg = get_api_config()
OUTPUT_DIR = _cfg["output_dir"]
PROCESSED_DIR = OUTPUT_DIR / "processed"
REPORTS_DIR = Path(__file__).parent.parent / "reports"
LOG_DIR = Path(__file__).parent.parent / "logs"

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "pld_api_explorer.log"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)

REPORT_PATH = REPORTS_DIR / "PLD_API_Exploration_Report.md"
TODAY = date.today().isoformat()


def load_csv(path: Path) -> pd.DataFrame:
    if path.exists():
        try:
            return pd.read_csv(path)
        except Exception as exc:
            log.warning(f"Could not load {path}: {exc}")
    return pd.DataFrame()


def format_table(df: pd.DataFrame, cols: list[str] | None = None, max_rows: int = 20) -> str:
    if df.empty:
        return "_No data available._\n"
    if cols:
        df = df[[c for c in cols if c in df.columns]]
    df = df.head(max_rows)
    lines = []
    header = "| " + " | ".join(str(c) for c in df.columns) + " |"
    sep = "| " + " | ".join("---" for _ in df.columns) + " |"
    lines.append(header)
    lines.append(sep)
    for _, row in df.iterrows():
        cells = []
        for val in row:
            cell = str(val) if pd.notna(val) else ""
            cell = cell.replace("|", "\\|").replace("\n", " ")
            if len(cell) > 120:
                cell = cell[:117] + "..."
            cells.append(cell)
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def build_report(
    index_df: pd.DataFrame,
    apps_df: pd.DataFrame,
    dc_df: pd.DataFrame,
    borough_counts_df: pd.DataFrame,
) -> str:
    sections = []

    # --- Header ---
    sections.append(f"# Planning London Datahub API Exploration Report\n")
    sections.append(f"**Generated:** {TODAY}  \n**Project:** pld_datahub_explorer  \n**Status:** Personal research / Orion-adjacent\n")

    # --- 1. Executive Summary ---
    total_indices = len(index_df) if not index_df.empty else "N/A"
    ok_indices = len(index_df[index_df["status"] == "OK"]) if not index_df.empty else "N/A"
    total_dc = len(dc_df) if not dc_df.empty else 0
    top_borough = (
        borough_counts_df.sort_values("signal_count", ascending=False).iloc[0]["borough"]
        if not borough_counts_df.empty and "signal_count" in borough_counts_df.columns
        else "N/A"
    )

    sections.append("## 1. Executive Summary\n")
    sections.append(
        f"The Planning London Datahub (PLD) API was probed across **{total_indices} indices**, "
        f"of which **{ok_indices}** responded successfully. "
        f"A keyword search across data centre and infrastructure terms returned **{total_dc} unique planning application records**. "
        f"Borough-level scanning identified **{top_borough}** as the borough with the highest signal count.\n\n"
        "This data source provides a publicly accessible planning layer that could usefully complement "
        "AI infrastructure site selection by providing planning activity context, development pipeline signals, "
        "and infrastructure-adjacent planning applications.\n"
    )

    # --- 2. Why This Data Source Matters ---
    sections.append("## 2. Why This Data Source Matters\n")
    sections.append(
        "AI infrastructure site selection requires understanding not just physical and power constraints, "
        "but also planning context: what is being built nearby, what has been approved, and what may signal "
        "future demand or infrastructure investment.\n\n"
        "The Planning London Datahub provides:\n"
        "- London-wide planning application data across all boroughs\n"
        "- Application types, descriptions, site addresses, and decision outcomes\n"
        "- A public, programmatically accessible Elasticsearch API\n"
        "- No authentication barrier for research access\n\n"
        "This makes it a potentially valuable public-sector planning layer for an Orion-style site selection tool.\n"
    )

    # --- 3. API Connectivity Status ---
    sections.append("## 3. API Connectivity Status\n")
    if not index_df.empty:
        ok = len(index_df[index_df["status"] == "OK"])
        fail = len(index_df[index_df["status"] != "OK"])
        sections.append(f"- Indices tested: {len(index_df)}\n- Successful: {ok}\n- Failed: {fail}\n")
    else:
        sections.append("_Index probe data not available. Run `01_probe_api.py` first._\n")

    # --- 4. Available Indices Tested ---
    sections.append("## 4. Available Indices Tested\n")
    if not index_df.empty:
        sections.append(format_table(index_df, cols=["index", "status", "total_hits"]))
    else:
        sections.append("_No data. Run `01_probe_api.py`._\n")

    # --- 5. Key Fields Found in Applications ---
    sections.append("## 5. Key Fields Found in Applications\n")
    if not index_df.empty and "fields" in index_df.columns:
        apps_row = index_df[index_df["index"] == "applications"]
        if not apps_row.empty:
            fields_str = apps_row.iloc[0].get("fields", "")
            if fields_str:
                fields_list = [f.strip() for f in str(fields_str).split(",")]
                sections.append(f"Fields found in `applications` index ({len(fields_list)} total):\n\n")
                sections.append("```\n" + "\n".join(fields_list) + "\n```\n")
            else:
                sections.append("_No field data extracted._\n")
        else:
            sections.append("_applications index not found in probe results._\n")
    elif not apps_df.empty:
        sections.append(f"Columns in sample applications CSV ({len(apps_df.columns)}):\n\n")
        sections.append("```\n" + "\n".join(apps_df.columns.tolist()) + "\n```\n")
    else:
        sections.append("_No field data. Run `01_probe_api.py` or `02_sample_applications.py`._\n")

    sections.append(
        "\n### Field Relevance for Site Selection\n\n"
        "| Field | Potential Use |\n"
        "| --- | --- |\n"
        "| `development_description` | Primary text for keyword / NLP signal extraction |\n"
        "| `lpa_name` | Borough filter for geographic scoping |\n"
        "| `application_type` | Filter full planning vs. prior approval |\n"
        "| `decision` | Approved / refused / pending — planning risk signal |\n"
        "| `site_address` / `postcode` | Geocoding and proximity analysis |\n"
        "| `valid_date` / `decision_date` | Pipeline timing signal |\n"
        "| `geometry` / `location` | Spatial joins with candidate site polygons |\n"
        "| `proposed_floorspace` | Non-residential floorspace growth signal |\n"
        "| `status` | Active pipeline filter |\n"
    )

    # --- 6. Data Centre Keyword Findings ---
    sections.append("## 6. Data Centre and Infrastructure Keyword Findings\n")
    if not dc_df.empty:
        if "matched_group" in dc_df.columns:
            counts = dc_df["matched_group"].value_counts()
            sections.append(f"Total unique records: **{len(dc_df)}**\n\n")
            sections.append("**Results by keyword group:**\n\n")
            sections.append("| Keyword Group | Records |\n| --- | --- |\n")
            for grp, cnt in counts.items():
                sections.append(f"| {grp} | {cnt} |\n")
            sections.append("\n")

        sections.append("**Sample records:**\n\n")
        display_cols = ["lpa_name", "lpa_app_no", "development_description", "decision", "matched_group"]
        sections.append(format_table(dc_df, cols=display_cols, max_rows=15))
    else:
        sections.append("_No keyword results found. Run `03_search_datacentre_signals.py`._\n")

    # --- 7. Borough-Level Signal Summary ---
    sections.append("## 7. Borough-Level Signal Summary\n")
    if not borough_counts_df.empty:
        sorted_df = borough_counts_df.sort_values("signal_count", ascending=False)
        sections.append(format_table(sorted_df, cols=["borough", "signal_count", "retrieved", "status"]))
    else:
        sections.append("_No borough scan data. Run `04_borough_keyword_scan.py`._\n")

    # --- 8. Use Cases ---
    sections.append("## 8. Potential AI Infrastructure and Orion-Adjacent Use Cases\n")
    sections.append(
        "| Use Case | How PLD Supports It |\n"
        "| --- | --- |\n"
        "| **Site selection context** | Identify planning activity (industrial, utilities, data centre) near candidate sites |\n"
        "| **Development pipeline signal** | Track what is being built or approved — demand proxy |\n"
        "| **Planning risk assessment** | Check planning history, refusal rates, and constraint-type applications |\n"
        "| **Non-residential floorspace growth** | Proposed floorspace field as urban demand signal |\n"
        "| **Infrastructure adjacency** | Substation, generator, and cooling applications near site polygons |\n"
        "| **Public sector data integration** | PLD as a free, authoritative London planning layer |\n"
        "| **Borough-level prioritisation** | Signal density by borough to inform where to look first |\n"
        "| **Future data fusion** | Combine with power availability, fibre maps, and commercial property data |\n"
    )

    # --- 9. Limitations ---
    sections.append("## 9. Limitations and Data Quality Issues\n")
    sections.append(
        "- **Not a data centre database.** PLD is a general planning register; data centre records depend on applicants "
        "correctly describing their projects in free-text fields.\n"
        "- **Keyword search may miss indirect descriptions.** Projects may describe power, cooling, or server infrastructure "
        "without using those exact terms.\n"
        "- **Field completeness varies by borough.** Some LPAs may not populate all fields consistently.\n"
        "- **Data needs cleaning and validation.** Address, postcode, and geometry fields require normalisation.\n"
        "- **No power capacity data.** PLD does not provide grid connection status, power availability, or cooling capacity.\n"
        "- **No fibre or connectivity data.** Telecoms planning applications are a weak proxy.\n"
        "- **No commercial property availability.** PLD describes planning status, not market availability.\n"
        "- **Borough name matching may be imperfect.** LPA name formats vary; some queries may undercount.\n"
        "- **API rate limits not documented.** Bulk queries should use sleep intervals.\n"
        "- **Future Orion use:** Treat PLD as planning and development context, not final feasibility evidence. "
        "It should complement, not replace, power, fibre, and real estate data layers.\n"
    )

    # --- 10. Next Steps ---
    sections.append("## 10. Recommended Next Steps\n")
    sections.append(
        "1. **Validate field names** against a broader sample (run `02_sample_applications.py` with larger size).\n"
        "2. **NLP keyword expansion** — use development_description text to identify indirect data centre signals.\n"
        "3. **Geocoding** — convert postcode / site_address to coordinates for spatial analysis.\n"
        "4. **Combine with power data** — overlay PLD applications with National Grid substation and NESO capacity data.\n"
        "5. **Track pipeline over time** — use `valid_date` and `decision_date` for temporal trend analysis.\n"
        "6. **Expand borough coverage** — extend scan to all 33 London boroughs.\n"
        "7. **Assessment decision:** Determine whether PLD integration is worth formalising as an Orion data layer, "
        "or whether it remains a personal research reference.\n"
        "8. **Consider REST API pagination** for larger data pulls (use `from` parameter with size).\n"
    )

    return "\n".join(sections)


def main():
    log.info("=== Report Generator: 05_export_orion_field_mapping.py ===")

    index_df = load_csv(PROCESSED_DIR / "index_field_summary.csv")
    apps_df = load_csv(PROCESSED_DIR / "applications_sample_flat.csv")
    dc_df = load_csv(PROCESSED_DIR / "datacentre_keyword_results.csv")
    borough_counts_df = load_csv(PROCESSED_DIR / "borough_signal_counts.csv")

    log.info(f"Loaded: index_df={len(index_df)}, apps_df={len(apps_df)}, dc_df={len(dc_df)}, borough_counts_df={len(borough_counts_df)}")

    report = build_report(index_df, apps_df, dc_df, borough_counts_df)
    REPORT_PATH.write_text(report, encoding="utf-8")

    log.info(f"Report saved: {REPORT_PATH}")
    print(f"\n--- Report Generated ---")
    print(f"  Path : {REPORT_PATH}")
    print(f"  Lines: {len(report.splitlines())}")
    log.info("=== 05_export_orion_field_mapping.py complete ===")


if __name__ == "__main__":
    main()
