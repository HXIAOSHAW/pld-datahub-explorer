"""
run_pipeline.py
---------------
Run the full PLD Datahub Explorer pipeline in order.

Steps:
  0. Validate config
  1. Probe API
  2. Sample applications
  3. Search data centre signals
  4. Borough keyword scan
  5. Analyse results
  6. Export report
"""

import importlib
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Ensure project src is on path when run from project root
sys.path.insert(0, str(Path(__file__).parent))


STEPS = [
    ("00 — Validate config",        "scripts.00_validate_config"),
    ("01 — Probe API",              "scripts.01_probe_api"),
    ("02 — Sample applications",    "scripts.02_sample_applications"),
    ("03 — DC signal search",       "scripts.03_search_datacentre_signals"),
    ("04 — Borough keyword scan",   "scripts.04_borough_keyword_scan"),
    ("05 — Analyse results",        "scripts.05_analyse_results"),
    ("06 — Export report",          "scripts.06_export_report"),
]


def run_step(label: str, module_path: str) -> tuple[bool, float]:
    """Import and run a step module's main(). Returns (success, elapsed_sec)."""
    t0 = time.time()
    try:
        mod = importlib.import_module(module_path)
        rc = mod.main()
        elapsed = time.time() - t0
        return (rc == 0 or rc is None), elapsed
    except SystemExit as exc:
        elapsed = time.time() - t0
        return exc.code == 0, elapsed
    except Exception as exc:
        elapsed = time.time() - t0
        print(f"  ERROR: {exc}", file=sys.stderr)
        return False, elapsed


def main() -> int:
    start = datetime.now(tz=timezone.utc)
    print("=" * 60)
    print("PLD Datahub Explorer — Full Pipeline")
    print(f"Started: {start.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print("=" * 60)

    results: list[tuple[str, bool, float]] = []

    for label, module_path in STEPS:
        print(f"\n▶  {label}")
        ok, elapsed = run_step(label, module_path)
        status = "✓ OK" if ok else "✗ FAILED"
        print(f"   {status}  ({elapsed:.1f}s)")
        results.append((label, ok, elapsed))

        if not ok and label.startswith("00"):
            print("\n  Config validation failed. Fix issues before continuing.")
            break

    # Summary
    print("\n" + "=" * 60)
    print("Pipeline Summary")
    print("=" * 60)
    all_ok = True
    for label, ok, elapsed in results:
        status = "✓" if ok else "✗"
        print(f"  {status}  {label:<40}  {elapsed:.1f}s")
        if not ok:
            all_ok = False

    elapsed_total = sum(e for _, _, e in results)
    print(f"\n  Total time: {elapsed_total:.1f}s")

    if all_ok:
        from src.config import settings
        report_path = settings["paths"]["reports_dir"] / "PLD_API_Exploration_Report.md"
        print(f"\n  Report: {report_path}")
        print("\n  Pipeline complete.")
        return 0
    else:
        print("\n  Pipeline completed with errors. Check logs/pld_api_explorer.log")
        return 1


if __name__ == "__main__":
    sys.exit(main())
