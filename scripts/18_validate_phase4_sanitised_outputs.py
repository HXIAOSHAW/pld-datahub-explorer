"""
scripts/18_validate_phase4_sanitised_outputs.py
-------------------------------------------------
Phase 4 / 4.1: Validate sanitised outputs for potential confidential data leakage.

Fail if any sanitised file contains:
  - Internal ID prefixes (ORION_, EdgeNebula)
  - UK postcode patterns (word-boundary-anchored, avoids false hex matches)
  - Column names: internal_candidate_id, confidential_notes, source
  - High-precision UK coordinates (>4 d.p.) — e.g. 51.50001 would be flagged
  - Sensitive keywords: "customer name", "client name", "supplier name", "supplier"
  - Real display_name or internal_candidate_id values from the private input file
  - Exact latitude or longitude values from the private input (>3 d.p.)

Exit code 0 = passed (no leakage detected)
Exit code 1 = leakage detected or file missing
"""

import csv
import logging
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings, get_project_root
from src.io_utils import ensure_dir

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

# ── Patterns that must NOT appear in sanitised outputs ───────────────────────

FORBIDDEN_PATTERNS: list[tuple[str, str]] = [
    # Internal IDs
    (r"\bORION_\d+",        "Internal candidate ID (ORION_XXX)"),
    (r"EdgeNebula",          "Company name (EdgeNebula)"),
    # UK postcode: require a non-alphanumeric boundary before the pattern to avoid
    # matching Unicode escape sequences like \u003ca or hex colour codes
    (r"(?<![A-Za-z0-9\\])[A-Z]{1,2}[0-9][0-9A-Z]?\s[0-9][A-Z]{2}\b", "UK postcode"),
    # High-precision candidate lat/lon (>4 d.p.) — only flag 51.xxx / 50.xxx / 52.xxx range
    # (UK latitudes). PLD cluster coordinates are rounded to 3 d.p. in sanitised map.
    (r"\b5[012]\.\d{5,}\b",  "High-precision UK coordinate (>4 d.p.)"),
    # Sensitive column names (check headers)
    (r"\binternal_candidate_id\b", "Column: internal_candidate_id"),
    (r"\bconfidential_notes\b",    "Column: confidential_notes"),
    # Sensitive terms — note: "client" appears in legal/technical text legitimately,
    # so only flag it when adjacent to "name" or in a context that suggests a company name
    (r"\bcustomer\s+name",    "Sensitive term: 'customer name'"),
    (r"\bclient\s+name",      "Sensitive term: 'client name'"),
    (r"\bsupplier\s+name",    "Sensitive term: 'supplier name'"),
    # Plain forms still caught if they appear standalone (likely confidential context)
    (r"\bsupplier\b",         "Sensitive term: supplier"),
]

FORBIDDEN_COLUMNS = {
    "internal_candidate_id",
    "confidential_notes",
    "source",
    "candidate_lat",
    "candidate_lon",
}

# ── Load private display names to check against ──────────────────────────────

def load_private_data() -> tuple[list[str], list[str], list[str]]:
    """
    Load sensitive values from the real private CSV (never from template).
    Returns (display_names, internal_ids, high_precision_coords).
    """
    private_csv = root / "data" / "private" / "orion_candidate_sites.csv"
    if not private_csv.exists():
        return [], [], []
    try:
        display_names: list[str] = []
        internal_ids:  list[str] = []
        coords:        list[str] = []
        with open(private_csv, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("display_name", "").strip():
                    display_names.append(row["display_name"].strip())
                if row.get("internal_candidate_id", "").strip():
                    internal_ids.append(row["internal_candidate_id"].strip())
                # High-precision coordinate strings (>3 d.p.)
                for col in ("latitude", "longitude"):
                    val = row.get(col, "").strip()
                    if val and "." in val and len(val.split(".")[-1]) > 3:
                        coords.append(val)
        return display_names, internal_ids, coords
    except Exception:
        return [], [], []


# ── Validators ────────────────────────────────────────────────────────────────

class LeakageError(Exception):
    pass


def check_text_patterns(text: str, file_label: str) -> list[str]:
    issues = []
    for pattern, desc in FORBIDDEN_PATTERNS:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            issues.append(f"  [{file_label}] LEAK: {desc} — found: {matches[:3]}")
    return issues


def check_csv_columns(path: Path, file_label: str) -> list[str]:
    issues = []
    try:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader, [])
        cols_lower = {c.lower().strip() for c in header}
        for col in FORBIDDEN_COLUMNS:
            if col in cols_lower:
                issues.append(f"  [{file_label}] LEAK: Forbidden column '{col}' found in header")
    except Exception as exc:
        issues.append(f"  [{file_label}] ERROR reading CSV: {exc}")
    return issues


def validate_file(
    path: Path,
    display_names: list[str],
    internal_ids: list[str],
    private_coords: list[str],
) -> list[str]:
    if not path.exists():
        return [f"  MISSING: {path}"]

    label = path.name
    text  = path.read_text(encoding="utf-8", errors="replace")
    issues = check_text_patterns(text, label)

    # CSV-specific column check
    if path.suffix == ".csv":
        issues += check_csv_columns(path, label)

    # Check real display names from private input
    for name in display_names:
        if name and name in text:
            issues.append(f"  [{label}] LEAK: Private display_name found: '{name}'")

    # Check internal candidate IDs
    for cid in internal_ids:
        if cid and cid in text:
            issues.append(f"  [{label}] LEAK: internal_candidate_id found: '{cid}'")

    # Check exact private coordinates
    for coord in private_coords:
        if coord and coord in text:
            issues.append(f"  [{label}] LEAK: Exact private coordinate found: '{coord}'")

    return issues


def main() -> int:
    log.info("=== 18_validate_phase4_sanitised_outputs.py: Leakage check ===")
    processed_dir = settings["paths"]["processed_dir"]
    san_dir       = root / "reports" / "phase4_real_candidates" / "sanitised"

    files_to_check = [
        processed_dir / "candidate_site_scores_v2_sanitised.csv",
        processed_dir / "candidate_proximity_results_v2_sanitised.csv",
        san_dir / "Sanitised_Candidate_Site_Intelligence_Cards_v2.md",
        san_dir / "PLD_Sanitised_Candidate_Proximity_Map.html",
        san_dir / "Sanitised_PLD_Phase4_Real_Candidate_Report.md",
    ]

    display_names, internal_ids, private_coords = load_private_data()
    if display_names or internal_ids:
        log.info(f"Loaded {len(display_names)} display names, {len(internal_ids)} IDs, "
                 f"{len(private_coords)} coords from private input for leakage check")

    all_issues: list[str] = []

    print("\n--- Sanitised Output Leakage Validation ---")
    for path in files_to_check:
        if not path.exists():
            msg = f"  MISSING  : {path.name}"
            print(msg)
            all_issues.append(msg)
            continue

        issues = validate_file(path, display_names, internal_ids, private_coords)
        if issues:
            all_issues.extend(issues)
            for iss in issues:
                print(iss)
        else:
            print(f"  PASS     : {path.name}")

    if all_issues:
        missing  = [i for i in all_issues if "MISSING" in i]
        leaks    = [i for i in all_issues if "LEAK" in i]
        errors   = [i for i in all_issues if "ERROR" in i]

        print(f"\n  ✗ Validation FAILED")
        print(f"    Missing files : {len(missing)}")
        print(f"    Leakage issues: {len(leaks)}")
        print(f"    Errors        : {len(errors)}")
        log.warning(f"Sanitised validation failed: {len(all_issues)} issue(s)")
        return 1

    print(f"\n  ✓ All sanitised outputs passed leakage validation.")
    log.info("Sanitised validation PASSED")
    log.info("=== 18_validate_phase4_sanitised_outputs.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
