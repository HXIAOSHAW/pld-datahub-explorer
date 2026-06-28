"""
run_phase2_validation.py
-------------------------
Run the Phase 2 validation and geospatial readiness pipeline.

Steps:
  07. Validate signal quality and classify records
  08. Deduplicate borough counts
  09. Prepare geospatial layer
  10. Generate manual review pack
  11. Generate Phase 2 report

Requires Phase 1 outputs in data/processed/.
"""

import importlib
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

STEPS = [
    ("07 — Validate signal quality",    "scripts.07_validate_signal_quality"),
    ("08 — Dedupe borough counts",      "scripts.08_dedupe_borough_counts"),
    ("09 — Prepare geospatial layer",   "scripts.09_prepare_geospatial_layer"),
    ("10 — Manual review pack",         "scripts.10_generate_manual_review_pack"),
    ("11 — Phase 2 report",             "scripts.11_generate_phase2_report"),
]


def run_step(label: str, module_path: str) -> tuple[bool, float]:
    t0 = time.time()
    try:
        mod = importlib.import_module(module_path)
        rc = mod.main()
        elapsed = time.time() - t0
        return (rc == 0 or rc is None), elapsed
    except SystemExit as exc:
        return exc.code == 0, time.time() - t0
    except Exception as exc:
        print(f"  ERROR in {label}: {exc}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return False, time.time() - t0


def main() -> int:
    start = datetime.now(tz=timezone.utc)
    print("=" * 60)
    print("PLD Datahub Explorer — Phase 2 Validation Pipeline")
    print(f"Started: {start.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print("=" * 60)

    results: list[tuple[str, bool, float]] = []
    for label, module_path in STEPS:
        print(f"\n▶  {label}")
        ok, elapsed = run_step(label, module_path)
        status = "✓ OK" if ok else "✗ FAILED"
        print(f"   {status}  ({elapsed:.1f}s)")
        results.append((label, ok, elapsed))
        if not ok:
            print(f"\n  Step failed. Check logs/pld_api_explorer.log for details.")
            break

    print("\n" + "=" * 60)
    print("Phase 2 Pipeline Summary")
    print("=" * 60)
    all_ok = True
    for label, ok, elapsed in results:
        status = "✓" if ok else "✗"
        print(f"  {status}  {label:<42}  {elapsed:.1f}s")
        if not ok:
            all_ok = False

    elapsed_total = sum(e for _, _, e in results)
    print(f"\n  Total time: {elapsed_total:.1f}s")

    if all_ok:
        from src.config import get_project_root
        phase2_dir = get_project_root() / "reports" / "phase2_validation"
        print(f"\n  Outputs:")
        print(f"    reports/phase2_validation/PLD_Phase2_Signal_Validation_Report.md")
        print(f"    reports/phase2_validation/Top_20_Data_Centre_Signal_Review.md")
        print(f"    data/processed/validated_signal_records.csv")
        print(f"    data/processed/borough_signal_counts_deduped.csv")
        print(f"    data/processed/pld_geospatial_ready_records.csv")
        print(f"    data/processed/top_20_manual_review_records.csv")
        print("\n  Phase 2 complete.")
        return 0
    else:
        print("\n  Phase 2 completed with errors.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
