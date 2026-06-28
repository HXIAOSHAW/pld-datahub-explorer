"""
scripts/07_validate_signal_quality.py
--------------------------------------
Phase 2: Validate and classify planning signal records.

Loads DC keyword results AND borough scan records, deduplicates them,
then applies rule-based signal classification to separate real data centre
signals from noise.

Classification categories (calibrated against real PLD descriptions):
  confirmed_data_centre     - explicit "data centre / campus" in description or site_name
  likely_data_centre        - combines server/cooling/generator/substation with industrial context
  server_room_or_it_upgrade - small-scale IT fit-out in existing building (office, uni, bank)
  supporting_power_or_cooling - generator/substation/chiller/plant as primary subject
  telecoms_or_fibre         - fibre, cameras, telecoms as primary subject
  generic_industrial        - industrial/warehouse without strong tech signal
  noise_or_unclear          - keyword match but no meaningful planning signal

Output: data/processed/validated_signal_records.csv
"""

import logging
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings, get_project_root
from src.io_utils import save_csv, load_csv, ensure_dir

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

# ---------------------------------------------------------------------------
# Classification rules — order matters; first match wins
# ---------------------------------------------------------------------------

def _norm(text) -> str:
    if not text or (isinstance(text, float)):
        return ""
    return str(text).lower().strip()


def _contains_any(text: str, terms: list[str]) -> bool:
    return any(t in text for t in terms)


CONFIRMED_DC_TERMS = [
    "data centre", "data center", "data centre campus", "data center campus",
    "data storage development", "data storage facility", "east havering data centre",
    "bulls bridge data centre", "barclays data centre",
]

LIKELY_DC_TERMS = [
    # Combination signals — matched below with multi-condition logic
]

SERVER_ROOM_MARKERS = [
    "server room", "server rack", "server infrastructure",
    "data room", "it room", "computer room",
]

IT_UPGRADE_CONTEXTS = [
    "office", "university", "banking", "bank", "fit-out", "fit out",
    "internal works", "internal refurbishment", "existing building",
    "within basement", "within the building", "within existing",
    "attraction", "museum", "school", "college", "nhs", "hospital",
]

POWER_COOLING_TERMS = [
    "substation", "electrical substation", "grid connection",
    "standby generator", "diesel generator", "backup generator",
    "generator house", "generator enclosure", "gas turbine",
    "energy centre", "battery storage", "hvac", "chiller",
    "cooling tower", "air handling", "mechanical plant",
    "district heating", "district energy",
]

TELECOMS_TERMS = [
    "fibre", "fiber", "telecommunications", "telecoms", "broadband",
    "telephone exchange", "mast", "antenna", "5g", "4g", "cctv cameras",
    "camera", "connectivity", "duct route",
]

INDUSTRIAL_ONLY_TERMS = [
    "industrial", "warehouse", "logistics", "distribution centre",
    "storage unit", "light industrial",
]

STRONG_TECHNICAL_COMBOS = [
    # pairs: if BOTH terms appear in combined text → likely_data_centre
    ("server", "cooling"),
    ("server", "generator"),
    ("server", "substation"),
    ("server", "data"),
    ("cooling", "substation"),
    ("generator", "substation"),
    ("cooling", "generator"),
    ("data", "cooling"),
    ("data", "substation"),
    ("data", "generator"),
    ("data", "industrial"),
    ("server", "industrial"),
]


def classify_record(row: pd.Series) -> tuple[str, str, str, bool]:
    """
    Returns (signal_category, signal_confidence, reason, needs_manual_review).
    Calibrated against actual PLD description patterns.
    """
    desc = _norm(row.get("description"))
    site = _norm(row.get("site_name"))
    combined = f"{desc} {site}"
    app_type = _norm(row.get("application_type_full") or row.get("application_type") or "")
    gia = row.get("total_gia_gained") or row.get("appdetails_total_gia_gained")
    try:
        gia_val = float(gia) if gia is not None and str(gia) not in ("", "nan") else None
    except (ValueError, TypeError):
        gia_val = None

    # ------------------------------------------------------------------
    # 1. Confirmed data centre
    # ------------------------------------------------------------------
    if _contains_any(combined, CONFIRMED_DC_TERMS):
        confidence = "High"
        reason = f"Description or site name contains confirmed data centre terminology"
        # Downgrade if it's clearly a small server room context
        if _contains_any(combined, SERVER_ROOM_MARKERS) and _contains_any(combined, IT_UPGRADE_CONTEXTS):
            return "server_room_or_it_upgrade", "Medium", "Contains data centre term but server room in upgrade context", True
        return "confirmed_data_centre", confidence, reason, False

    # ------------------------------------------------------------------
    # 2. Server room / IT upgrade (before likely_data_centre check)
    # ------------------------------------------------------------------
    has_server_room = _contains_any(combined, SERVER_ROOM_MARKERS)
    has_it_context = _contains_any(combined, IT_UPGRADE_CONTEXTS)
    if has_server_room and has_it_context:
        return "server_room_or_it_upgrade", "High", "Server room in office/institutional/banking context", False
    if has_server_room and not has_it_context:
        # Could still be a small-scale server room — flag for review
        if gia_val is not None and gia_val > 1000:
            return "likely_data_centre", "Medium", "Large server room (>1000 sqm GIA) — may be significant", True
        return "server_room_or_it_upgrade", "Medium", "Server room without clear industrial context", True

    # ------------------------------------------------------------------
    # 3. Likely data centre (strong multi-signal combinations)
    # ------------------------------------------------------------------
    matched_combos = [
        f"{a}+{b}" for a, b in STRONG_TECHNICAL_COMBOS
        if a in combined and b in combined
    ]
    has_industrial = _contains_any(combined, INDUSTRIAL_ONLY_TERMS)
    has_power = _contains_any(combined, POWER_COOLING_TERMS)

    if matched_combos and (has_industrial or gia_val is not None and gia_val > 500):
        reason = f"Multi-signal combination: {', '.join(matched_combos[:3])}"
        confidence = "High" if len(matched_combos) >= 3 else "Medium"
        return "likely_data_centre", confidence, reason, True

    # ------------------------------------------------------------------
    # 4. Supporting power or cooling (standalone)
    # ------------------------------------------------------------------
    if has_power and not matched_combos:
        power_terms_found = [t for t in POWER_COOLING_TERMS if t in combined]
        confidence = "High" if "substation" in combined or "energy centre" in combined else "Medium"
        return "supporting_power_or_cooling", confidence, f"Power/cooling: {', '.join(power_terms_found[:3])}", False

    # ------------------------------------------------------------------
    # 5. Telecoms / fibre
    # ------------------------------------------------------------------
    if _contains_any(combined, TELECOMS_TERMS):
        telecoms_found = [t for t in TELECOMS_TERMS if t in combined]
        confidence = "Medium" if "fibre" in combined or "telecommunications" in combined else "Low"
        return "telecoms_or_fibre", confidence, f"Telecoms: {', '.join(telecoms_found[:3])}", False

    # ------------------------------------------------------------------
    # 6. Generic industrial
    # ------------------------------------------------------------------
    if has_industrial:
        return "generic_industrial", "Low", "Industrial/warehouse without strong technical signal", False

    # ------------------------------------------------------------------
    # 7. Noise or unclear
    # ------------------------------------------------------------------
    matched_terms_str = _norm(row.get("matched_terms") or "")
    return "noise_or_unclear", "Low", f"Weak keyword match: {matched_terms_str[:80]}", False


def dedup_records(df: pd.DataFrame) -> pd.DataFrame:
    """
    Deduplicate using best available key in priority order:
      1. id (Elasticsearch _id — most reliable)
      2. lpa_name + lpa_app_no
      3. site_name + first 80 chars of description
    Keep the record with the highest relevance_score when deduplicating.
    """
    original_len = len(df)

    # Ensure relevance_score is numeric for sorting
    if "relevance_score" in df.columns:
        df["relevance_score"] = pd.to_numeric(df["relevance_score"], errors="coerce").fillna(0)

    # Sort by score desc so keep='first' retains the highest-scored record
    df = df.sort_values("relevance_score", ascending=False)

    # Pass 1: dedupe by id
    has_id = df["id"].notna() & (df["id"].str.strip() != "")
    deduped_by_id = df[has_id].drop_duplicates(subset=["id"], keep="first")
    remaining = df[~has_id]

    # Pass 2: dedupe remaining by lpa_name + lpa_app_no
    has_appno = (
        remaining["lpa_app_no"].notna() & (remaining["lpa_app_no"].astype(str).str.strip() != "") &
        remaining["lpa_name"].notna()
    )
    deduped_by_appno = remaining[has_appno].drop_duplicates(
        subset=["lpa_name", "lpa_app_no"], keep="first"
    )
    remaining2 = remaining[~has_appno]

    # Pass 3: dedupe remaining by site_name + description stub
    if not remaining2.empty:
        remaining2 = remaining2.copy()
        remaining2["_desc_stub"] = remaining2["description"].fillna("").str[:80]
        remaining2["_site_key"] = remaining2["site_name"].fillna("") + "|" + remaining2["_desc_stub"]
        deduped_by_site = remaining2.drop_duplicates(subset=["_site_key"], keep="first").drop(
            columns=["_desc_stub", "_site_key"], errors="ignore"
        )
    else:
        deduped_by_site = remaining2

    result = pd.concat([deduped_by_id, deduped_by_appno, deduped_by_site], ignore_index=True)
    log.info(f"Deduplicated: {original_len} → {len(result)} records")
    return result


def main() -> int:
    log.info("=== 07_validate_signal_quality.py: Phase 2 signal validation ===")
    processed_dir = settings["paths"]["processed_dir"]

    # Load both data sources
    dc_df = load_csv(processed_dir / "datacentre_keyword_results.csv")
    bk_df = load_csv(processed_dir / "borough_keyword_scan.csv")

    if dc_df.empty and bk_df.empty:
        log.error("No input data found. Run Phase 1 first.")
        return 1

    log.info(f"Input: DC={len(dc_df)} rows, Borough scan={len(bk_df)} rows")

    # Combine, marking source
    dc_df["data_source"] = "dc_keyword_search"
    bk_df["data_source"] = "borough_keyword_scan"
    combined = pd.concat([dc_df, bk_df], ignore_index=True)
    log.info(f"Combined before dedup: {len(combined)} rows")

    # Deduplicate
    deduped = dedup_records(combined)

    # Classify
    classifications = deduped.apply(classify_record, axis=1)
    deduped["signal_category"] = [c[0] for c in classifications]
    deduped["signal_confidence"] = [c[1] for c in classifications]
    deduped["reason_for_classification"] = [c[2] for c in classifications]
    deduped["needs_manual_review"] = [c[3] for c in classifications]

    out = save_csv(deduped, processed_dir / "validated_signal_records.csv")

    # Summary
    cat_counts = deduped["signal_category"].value_counts()
    conf_counts = deduped["signal_confidence"].value_counts()
    review_count = deduped["needs_manual_review"].sum()

    print(f"\n--- Signal Validation Summary ---")
    print(f"  Input records  : {len(combined)} (DC: {len(dc_df)}, Borough: {len(bk_df)})")
    print(f"  After dedup    : {len(deduped)}")
    print(f"\n  Signal categories:")
    for cat, cnt in cat_counts.items():
        print(f"    {cat:<35} {cnt}")
    print(f"\n  Confidence:")
    for conf, cnt in conf_counts.items():
        print(f"    {conf:<10} {cnt}")
    print(f"\n  Needs manual review: {review_count}")
    print(f"  Output: {out}")

    log.info("=== 07_validate_signal_quality.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
