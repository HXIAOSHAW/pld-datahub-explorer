"""
src/report_writer.py
--------------------
Generate the PLD API Exploration Report markdown document.
Reads processed CSVs and config to produce a self-contained report.
"""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import settings, get_project_root
from src.io_utils import load_csv

log = logging.getLogger(__name__)


def _md_table(df: pd.DataFrame, cols: list[str] | None = None, max_rows: int = 25) -> str:
    if df is None or df.empty:
        return "_No data available._\n"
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
            cells.append(s[:120] + "…" if len(s) > 120 else s)
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def build_report(
    index_df: pd.DataFrame,
    apps_df: pd.DataFrame,
    dc_df: pd.DataFrame,
    borough_counts_df: pd.DataFrame,
    top_records_df: pd.DataFrame,
    kw_summary_df: pd.DataFrame,
) -> str:
    today = date.today().isoformat()
    root = get_project_root()

    sections: list[str] = []

    # ── Header ──────────────────────────────────────────────────────────────
    sections.append(
        f"# Planning London Datahub API Exploration Report\n\n"
        f"**Generated:** {today}  \n"
        f"**Project:** pld_datahub_explorer  \n"
        f"**Classification:** Personal research / Orion-adjacent  \n"
        f"**Status:** Exploratory — not production work\n"
    )

    # ── 1. Executive Summary ─────────────────────────────────────────────────
    ok_count = len(index_df[index_df["reachable"] == True]) if not index_df.empty and "reachable" in index_df.columns else "?"
    total_idx = len(index_df) if not index_df.empty else "?"
    total_dc = len(dc_df) if not dc_df.empty else 0
    high_count = len(dc_df[dc_df["relevance_label"] == "High"]) if not dc_df.empty and "relevance_label" in dc_df.columns else 0
    top_borough = (
        borough_counts_df.sort_values("total_matches", ascending=False).iloc[0]["borough"]
        if not borough_counts_df.empty and "total_matches" in borough_counts_df.columns
        else "N/A"
    )

    sections.append(
        f"## 1. Executive Summary\n\n"
        f"The Planning London Datahub (PLD) API was tested across **{total_idx} indices**, "
        f"of which **{ok_count}** were reachable. "
        f"The `applications` index contains 10,000+ records (API window cap).\n\n"
        f"A keyword search for data centre and infrastructure planning signals returned "
        f"**{total_dc} unique records**, of which **{high_count}** scored High relevance "
        f"(direct data centre terminology). "
        f"Borough-level scanning identified **{top_borough}** as the borough with the highest total signal count.\n\n"
        f"**Key finding:** PLD provides a publicly accessible, programmatically explorable planning layer "
        f"that can usefully complement AI infrastructure site selection by providing planning activity context, "
        f"development pipeline signals, and infrastructure-adjacent planning applications. "
        f"It is **not** a dedicated data centre database and does not directly provide power, "
        f"fibre, or commercial property data.\n"
    )

    # ── 2. Research Context ──────────────────────────────────────────────────
    sections.append(
        "## 2. Research Context\n\n"
        "This project explores the Planning London Datahub API following the NLA AI in the Built "
        "Environment event (May 2026), where Simon Long recommended it as a publicly available "
        "planning data source worth investigating for AI infrastructure site selection.\n\n"
        "The goal is to assess whether PLD can provide:\n"
        "- Planning activity context around candidate AI infrastructure sites\n"
        "- Development pipeline signals (what is being approved nearby)\n"
        "- Infrastructure investment signals (substations, generators, energy centres)\n"
        "- Borough-level planning appetite for large-scale industrial/technical development\n\n"
        "This is exploratory personal research. No company data is used. "
        "Integration decisions should follow a separate, deliberate review process.\n"
    )

    # ── 3. API Documentation and Reproducibility ─────────────────────────────
    sections.append(
        "## 3. API Documentation and Reproducibility\n\n"
        "All API connection details are centralised to avoid hardcoding across scripts.\n\n"
        "| Asset | Path |\n"
        "| --- | --- |\n"
        "| Official PDF | `docs/source/planninglondondatahub_api_connection_technical_documentation_v1.pdf` |\n"
        "| Machine-readable config | `config/pld_api_connection.yaml` |\n"
        "| Query templates | `config/pld_query_templates.json` |\n"
        "| Human-readable quickstart | `docs/API_QUICKSTART.md` |\n\n"
        "Scripts read API settings via `src/config.py`, which loads YAML first and allows `.env` overrides. "
        "The `PLDClient` in `src/pld_client.py` uses shared config and does not hardcode credentials. "
        "This structure supports reproducible exploration and straightforward migration to a VM if needed.\n"
    )

    # ── 4. API Connectivity Status ───────────────────────────────────────────
    sections.append("## 4. API Connectivity Status\n")
    if not index_df.empty:
        sections.append(_md_table(index_df, cols=["index", "reachable", "hit_count_sample", "error_message"]))
    else:
        sections.append("_Run `scripts/01_probe_api.py` to generate this data._\n")

    # ── 5. Available Indices Tested ──────────────────────────────────────────
    sections.append("## 5. Available Indices Tested\n")
    if not index_df.empty and "fields_found" in index_df.columns:
        sections.append(_md_table(index_df, cols=["index", "reachable", "hit_count_sample", "fields_found"]))
    else:
        sections.append("_No index summary data._\n")

    # ── 6. Key Fields Found in Applications ─────────────────────────────────
    sections.append("## 6. Key Fields Found in Applications\n")
    if not apps_df.empty:
        fields = [c for c in apps_df.columns if not c.startswith("appdetails_")]
        sections.append(
            f"The `applications` index exposes **{len(apps_df.columns)} columns** after flattening "
            f"(from 52 raw fields in `_source`).\n\n"
            "### Confirmed useful fields\n\n"
            "| Field | Description | Site Selection Use |\n"
            "| --- | --- | --- |\n"
            "| `description` | Free-text project description | Primary keyword / NLP signal |\n"
            "| `lpa_name` / `borough` | Planning authority / borough | Geographic filtering |\n"
            "| `application_type` / `application_type_full` | Application category | Filter type of approval |\n"
            "| `decision` / `status` | Outcome and current state | Planning risk signal |\n"
            "| `site_name` / `street_name` / `postcode` | Site identification | Geocoding / proximity |\n"
            "| `valid_date` / `decision_date` | Application timeline | Pipeline timing |\n"
            "| `centroid_lat` / `centroid_lon` | WGS84 centroid | Spatial joins |\n"
            "| `wgs84_polygon` | Site boundary polygon | Spatial analysis |\n"
            "| `total_gia_gained` (in `application_details`) | GIA gained | Floorspace growth signal |\n"
            "| `url_planning_app` | Link to LPA record | Source verification |\n"
            "\n"
        )
    else:
        sections.append("_Run `scripts/02_sample_applications.py`._\n")

    # ── 7. Data Centre and Infrastructure Keyword Findings ───────────────────
    sections.append("## 7. Data Centre and Infrastructure Keyword Findings\n")
    if not dc_df.empty:
        if "relevance_label" in dc_df.columns:
            vc = dc_df["relevance_label"].value_counts()
            sections.append(
                f"Total unique records: **{len(dc_df)}**  \n"
                f"High relevance: **{vc.get('High', 0)}** | "
                f"Medium: **{vc.get('Medium', 0)}** | "
                f"Low: **{vc.get('Low', 0)}**\n\n"
            )
        if not kw_summary_df.empty:
            sections.append("**By keyword group:**\n\n")
            sections.append(_md_table(kw_summary_df))
        sections.append("\n**Sample high-relevance records:**\n\n")
        hi = dc_df[dc_df["relevance_label"] == "High"] if "relevance_label" in dc_df.columns else dc_df
        sections.append(_md_table(
            hi,
            cols=["lpa_name", "lpa_app_no", "site_name", "description", "decision", "relevance_label"],
            max_rows=10,
        ))
    else:
        sections.append("_Run `scripts/03_search_datacentre_signals.py`._\n")

    # ── 8. Borough-Level Signal Summary ─────────────────────────────────────
    sections.append("## 8. Borough-Level Signal Summary\n")
    if not borough_counts_df.empty:
        sorted_b = borough_counts_df.sort_values("total_matches", ascending=False)
        sections.append(_md_table(sorted_b))
    else:
        sections.append("_Run `scripts/04_borough_keyword_scan.py`._\n")

    # ── 9. Top Relevant Records ──────────────────────────────────────────────
    sections.append("## 9. Top Relevant Records for Manual Review\n")
    if not top_records_df.empty:
        sections.append(_md_table(
            top_records_df,
            cols=["lpa_name", "lpa_app_no", "site_name", "description", "decision", "relevance_score", "relevance_label"],
            max_rows=15,
        ))
    else:
        sections.append("_Run `scripts/05_analyse_results.py`._\n")

    # ── 10. Potential Use Cases ──────────────────────────────────────────────
    sections.append(
        "## 10. Potential AI Infrastructure and Orion-Adjacent Use Cases\n\n"
        "| Use Case | How PLD Supports It |\n"
        "| --- | --- |\n"
        "| **Planning activity context** | Identify approved/pending DC, industrial, utility applications near candidate sites |\n"
        "| **Development pipeline signal** | Track what is being planned and approved — demand proxy |\n"
        "| **Planning risk assessment** | Check refusal history and competing applications in the same LPA |\n"
        "| **Non-residential floorspace growth** | `total_gia_gained` as commercial demand signal |\n"
        "| **Infrastructure adjacency** | Substation, generator, cooling approvals as infrastructure investment signal |\n"
        "| **Borough-level prioritisation** | Signal density by borough to triage candidate geographies |\n"
        "| **Spatial proximity analysis** | Use `centroid_lat/lon` and `wgs84_polygon` for radius queries |\n"
        "| **Future data fusion** | Combine with National Grid capacity data, fibre maps, commercial property feeds |\n"
    )

    # ── 11. Limitations ──────────────────────────────────────────────────────
    sections.append(
        "## 11. Limitations and Data Quality Issues\n\n"
        "- **Not a data centre database.** PLD is a general planning register. DC records depend on "
        "applicants correctly describing their projects in the free-text `description` field.\n"
        "- **Keyword search may miss indirect descriptions.** Projects may describe cooling, power, "
        "or server infrastructure without using those exact terms.\n"
        "- **Field completeness varies by borough.** Some LPAs populate fewer fields.\n"
        "- **Data requires cleaning and validation.** Address, postcode, and geometry need normalisation.\n"
        "- **No power capacity data.** PLD does not provide grid connection status, available MW, or substation capacity.\n"
        "- **No fibre or dark fibre data.** Telecoms planning applications are a weak proxy.\n"
        "- **No commercial property availability.** PLD describes planning status, not market availability.\n"
        "- **London-only.** National planning coverage requires separate sources (DLUHC, LPAs, Planning Portal).\n"
        "- **10,000 record API window.** Full extraction requires scroll API or `from`+`size` pagination.\n"
        "- **Borough name matching may be imperfect.** LPA name formats vary across the dataset.\n"
        "- **Exploratory scoring is not feasibility analysis.** The `relevance_score` is a keyword signal "
        "for manual review prioritisation, not a site selection score.\n"
    )

    # ── 12. Recommended Next Steps ───────────────────────────────────────────
    sections.append(
        "## 12. Recommended Next Steps\n\n"
        "1. **Validate high-relevance records** — manually review top-scored records to assess data quality.\n"
        "2. **NLP expansion** — apply simple NER or regex to `description` to capture indirect infrastructure signals.\n"
        "3. **Geocoding** — convert `postcode` / `centroid_lat/lon` for spatial analysis and proximity scoring.\n"
        "4. **Expand borough coverage** — extend scan to all 33 London boroughs.\n"
        "5. **Temporal analysis** — use `valid_date` / `decision_date` to track infrastructure investment trends.\n"
        "6. **Cross-layer fusion** — combine PLD with National Grid capacity data and commercial property feeds.\n"
        "7. **Pagination** — implement `from`+`size` loop to extract full result sets beyond the 10,000 window.\n"
        "8. **Licence review** — confirm GLA open data licence terms for any commercial or product use.\n"
    )

    # ── 13. Integration Decision ─────────────────────────────────────────────
    sections.append(
        "## 13. Decision: Keep Local, Move to VM, or Consider Future Orion Integration\n\n"
        "| Option | Assessment |\n"
        "| --- | --- |\n"
        "| **Keep local** | Appropriate now. Findings are exploratory and data volumes are small. |\n"
        "| **Move to VM** | Appropriate if regular large-scale extractions are needed (full London pagination). |\n"
        "| **Consider Orion integration** | Only after: (a) signal quality is validated, (b) GLA licence reviewed, "
        "(c) field model is formalised, (d) engineering story proposed and reviewed. |\n\n"
        "**Current recommendation:** Remain as local personal research. The keyword signal quality is "
        "promising (confirmed real data centre records in Ealing and Havering). "
        "The next evidence step is geocoded proximity scoring against candidate sites. "
        "If that produces actionable results, propose PLD as a future Orion planning data layer — "
        "but as a deliberate, reviewed addition, not an automatic migration.\n"
    )

    return "\n".join(sections)
