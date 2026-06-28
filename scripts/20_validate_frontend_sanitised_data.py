"""
Script 20: Validate Frontend Sanitised Data
============================================
Checks all files in frontend/public/data/sanitised/ for leakage of
confidential or internal-only content.

Fails (exit code 1) if any forbidden pattern is detected.
"""

import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SANITISED_DIR = BASE_DIR / "frontend" / "public" / "data" / "sanitised"

FORBIDDEN = [
    (r"ORION_",                         "ORION_ internal prefix"),
    (r"EdgeNebula",                      "EdgeNebula company name"),
    (r"internal_candidate_id",           "internal_candidate_id field"),
    (r"confidential_notes",              "confidential_notes field"),
    (r"\b[A-Z]{1,2}\d[A-Z\d]? \d[A-Z]{2}\b",  "UK postcode pattern"),
    (r'"source"\s*:',                    "source field"),
    (r'"customer"\s*:',                  "customer field"),
    (r'"client"\s*:',                    "client field"),
    (r'"supplier"\s*:',                  "supplier field"),
]


def validate_file(path: Path) -> list[str]:
    with open(path, encoding="utf-8") as f:
        content = f.read()
    issues = []
    for pattern, label in FORBIDDEN:
        if re.search(pattern, content):
            issues.append(f"  FAIL [{label}]  pattern: {pattern}")
    return issues


def main():
    print("\n=== Script 20: Validate Frontend Sanitised Data ===\n")

    if not SANITISED_DIR.exists():
        print(f"ERROR: Sanitised data directory not found: {SANITISED_DIR}")
        print("Run 'make frontend-data' first.")
        sys.exit(1)

    json_files = list(SANITISED_DIR.glob("*.json"))
    if not json_files:
        print("ERROR: No JSON files found in sanitised directory.")
        print("Run 'make frontend-data' first.")
        sys.exit(1)

    all_clear = True
    for path in sorted(json_files):
        issues = validate_file(path)
        rel = path.relative_to(BASE_DIR)
        if issues:
            print(f"[FAIL] {rel}")
            for issue in issues:
                print(issue)
            all_clear = False
        else:
            print(f"[PASS] {rel}")

    print()
    if all_clear:
        print("✓ All sanitised frontend data files passed leakage validation.")
        sys.exit(0)
    else:
        print("✗ Leakage detected in one or more files. Fix before sharing externally.")
        sys.exit(1)


if __name__ == "__main__":
    main()
