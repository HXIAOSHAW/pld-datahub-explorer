"""
scripts/00_validate_config.py
------------------------------
Validate that the project is fully configured and ready to run.

Checks:
- Required config and doc files exist
- YAML and JSON configs are valid and non-empty
- API base_url and headers are set
- Indices list is loaded
- Output directories exist (creates them if missing)

Exit code 0 = all good. Exit code 1 = issues found.
"""

import json
import sys
from pathlib import Path

import yaml

# Allow running from project root
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings, validate, get_project_root


def check_yaml_valid(path: Path) -> tuple[bool, str]:
    try:
        with path.open(encoding="utf-8") as f:
            data = yaml.safe_load(f)
        if not data:
            return False, "empty"
        return True, f"{len(data)} top-level keys"
    except yaml.YAMLError as exc:
        return False, str(exc)


def check_json_valid(path: Path) -> tuple[bool, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not data:
            return False, "empty"
        return True, f"{len(data)} top-level keys"
    except Exception as exc:
        return False, str(exc)


def main() -> int:
    root = get_project_root()
    print("=" * 60)
    print("PLD Datahub Explorer — Config Validation")
    print("=" * 60)

    issues: list[str] = []
    ok_items: list[str] = []

    def check(label: str, result: bool, detail: str = "") -> None:
        if result:
            ok_items.append(f"  ✓  {label}" + (f" ({detail})" if detail else ""))
        else:
            issues.append(f"  ✗  {label}" + (f": {detail}" if detail else ""))

    # --- Required files ---
    print("\n[1] Required files")
    required_files = {
        "config/pld_api_connection.yaml": root / "config" / "pld_api_connection.yaml",
        "config/pld_query_templates.json": root / "config" / "pld_query_templates.json",
        "config/keywords.yaml": root / "config" / "keywords.yaml",
        "config/boroughs.yaml": root / "config" / "boroughs.yaml",
        "docs/API_QUICKSTART.md": root / "docs" / "API_QUICKSTART.md",
        "docs/source/PLD_API_PDF": root / "docs" / "source" / "planninglondondatahub_api_connection_technical_documentation_v1.pdf",
    }
    for label, path in required_files.items():
        check(label, path.exists(), "" if path.exists() else "NOT FOUND")

    # --- YAML validity ---
    print("\n[2] Config file validity")
    yaml_path = root / "config" / "pld_api_connection.yaml"
    if yaml_path.exists():
        ok, detail = check_yaml_valid(yaml_path)
        check("pld_api_connection.yaml is valid YAML", ok, detail)

    json_path = root / "config" / "pld_query_templates.json"
    if json_path.exists():
        ok, detail = check_json_valid(json_path)
        check("pld_query_templates.json is valid JSON", ok, detail)

    kw_path = root / "config" / "keywords.yaml"
    if kw_path.exists():
        ok, detail = check_yaml_valid(kw_path)
        check("keywords.yaml is valid YAML", ok, detail)

    boroughs_path = root / "config" / "boroughs.yaml"
    if boroughs_path.exists():
        ok, detail = check_yaml_valid(boroughs_path)
        check("boroughs.yaml is valid YAML", ok, detail)

    # --- Settings ---
    print("\n[3] API settings")
    api = settings["api"]
    check("base_url is set", bool(api.get("base_url")), api.get("base_url", "MISSING"))
    check("headers are set", bool(api.get("headers")), str(list(api.get("headers", {}).keys())))
    check("indices list is loaded", bool(api.get("indices")), f"{len(api.get('indices', []))} indices")
    check("timeout_seconds > 0", api.get("timeout_seconds", 0) > 0, str(api.get("timeout_seconds")))
    check("sleep_seconds >= 0", api.get("sleep_seconds", -1) >= 0, str(api.get("sleep_seconds")))

    # --- Output directories (create if missing) ---
    print("\n[4] Output directories")
    paths = settings["paths"]
    for name in ["raw_dir", "processed_dir", "reports_dir", "logs_dir"]:
        p = paths[name]
        p.mkdir(parents=True, exist_ok=True)
        try:
            label = str(p.relative_to(root))
        except ValueError:
            label = str(p)
        check(name, p.exists(), label)

    # --- Print results ---
    print()
    for item in ok_items:
        print(item)
    if issues:
        print()
        for issue in issues:
            print(issue)

    print()
    if issues:
        print(f"RESULT: {len(issues)} issue(s) found. Fix before running the pipeline.")
        return 1
    else:
        print(f"RESULT: All checks passed. Project is ready to run.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
