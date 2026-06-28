"""
run_phase3_proximity.py
------------------------
Run the Phase 3 proximity scoring pipeline.

Steps:
  11. Cluster planning records
  12. Candidate proximity scoring
  13. Generate candidate site intelligence cards
  14. Generate Phase 3 report

Requires Phase 2 outputs in data/processed/.
"""

import importlib
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

STEPS = [
    ("11 — Cluster planning records",       "scripts.11_cluster_planning_records"),
    ("12 — Candidate proximity scoring",    "scripts.12_candidate_proximity_scoring"),
    ("13 — Site intelligence cards",        "scripts.13_generate_candidate_site_cards"),
    ("14 — Phase 3 report",                 "scripts.14_generate_phase3_report"),
]


def run_step(label: str, module_path: str) -> tuple[bool, float]:
    t0 = time.time()
    try:
        mod = importlib.import_module(module_path)
        rc = mod.main()
        return (rc == 0 or rc is None), time.time() - t0
    except SystemExit as exc:
        return exc.code == 0, time.time() - t0
    except Exception as exc:
        print(f"  ERROR in {label}: {exc}", file=sys.stderr)
        import traceback; traceback.print_exc()
        return False, time.time() - t0


def main() -> int:
    start = datetime.now(tz=timezone.utc)
    print("=" * 60)
    print("PLD Datahub Explorer — Phase 3 Proximity Scoring")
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
            print(f"\n  Step failed. Check logs/pld_api_explorer.log")
            break

    print("\n" + "=" * 60)
    print("Phase 3 Pipeline Summary")
    print("=" * 60)
    all_ok = True
    for label, ok, elapsed in results:
        status = "✓" if ok else "✗"
        print(f"  {status}  {label:<44}  {elapsed:.1f}s")
        if not ok:
            all_ok = False

    total = sum(e for _, _, e in results)
    print(f"\n  Total time: {total:.1f}s")

    if all_ok:
        from src.config import settings, get_project_root
        processed_dir = settings["paths"]["processed_dir"]

        # Print key results
        try:
            import pandas as pd
            clusters = pd.read_csv(processed_dir / "pld_site_clusters.csv")
            scores = pd.read_csv(processed_dir / "candidate_site_scores.csv")
            dc_clusters = clusters[clusters["confirmed_data_centre_records"] > 0]
            spatial = clusters[clusters["has_valid_coordinates"] == True]  # noqa: E712

            print(f"\n  Clusters created    : {len(clusters)} total, {len(spatial)} with coordinates")
            print(f"  DC clusters (High)  : {len(dc_clusters)}")
            print(f"\n  Candidate scores:")
            for _, r in scores.sort_values("planning_intelligence_score", ascending=False).iterrows():
                print(f"    {r['candidate_id']:<12} {r['candidate_name'][:38]:<38}  "
                      f"Score={int(r['planning_intelligence_score']):>3}  {r['score_label']}")
        except Exception as exc:
            print(f"  (Could not print summary: {exc})")

        root = get_project_root()
        print(f"\n  Outputs:")
        print(f"    reports/phase3_proximity/PLD_Phase3_Proximity_Scoring_Report.md")
        print(f"    reports/phase3_proximity/Candidate_Site_Intelligence_Cards.md")
        print(f"    data/processed/pld_site_clusters.csv")
        print(f"    data/processed/candidate_site_scores.csv")
        print(f"    data/processed/candidate_proximity_results.csv")
        print("\n  Phase 3 complete.")
        return 0
    else:
        print("\n  Phase 3 completed with errors.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
