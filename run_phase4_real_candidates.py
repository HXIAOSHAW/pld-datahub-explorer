"""
run_phase4_real_candidates.py
------------------------------
Run the Phase 4 real-candidate pipeline.

Steps:
  15. Scoring v2
  16. Site cards v2 (internal + sanitised)
  17. Map visualisation (internal + sanitised)
  19. Phase 4 reports (internal + sanitised)
  18. Sanitised output leakage validation

Requires Phase 3 outputs (pld_site_clusters.csv, validated_signal_records.csv).
"""

import importlib
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

STEPS = [
    ("15 — Scoring v2",                  "scripts.15_candidate_proximity_scoring_v2"),
    ("16 — Site cards v2",               "scripts.16_generate_candidate_site_cards_v2"),
    ("17 — Map visualisation",           "scripts.17_generate_phase4_map"),
    ("19 — Phase 4 reports",             "scripts.19_generate_phase4_report"),
    ("18 — Sanitised leakage validation","scripts.18_validate_phase4_sanitised_outputs"),
]


def run_step(label: str, module_path: str) -> tuple[bool, float]:
    t0 = time.time()
    try:
        mod = importlib.import_module(module_path)
        rc  = mod.main()
        return (rc == 0 or rc is None), time.time() - t0
    except SystemExit as exc:
        return exc.code == 0, time.time() - t0
    except Exception as exc:
        print(f"  ERROR in {label}: {exc}", file=sys.stderr)
        import traceback; traceback.print_exc()
        return False, time.time() - t0


def main() -> int:
    start = datetime.now(tz=timezone.utc)
    print("=" * 65)
    print("PLD Datahub Explorer — Phase 4: Real Candidate Validation")
    print(f"Started: {start.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print("=" * 65)

    # Pre-flight: report which candidate input will be used
    priv_real = Path("data/private/orion_candidate_sites.csv")
    if priv_real.exists():
        print(f"\n  Candidate input mode: PRIVATE (data/private/orion_candidate_sites.csv)")
        print(f"  Template file       : ignored (documentation only)")
    else:
        print(f"\n  Candidate input mode: TEST (data/input/candidate_sites.csv)")
        print(f"  Template file       : ignored (documentation only)")
        print(f"  To use real Orion candidates: populate data/private/orion_candidate_sites.csv")

    results: list[tuple[str, bool, float]] = []
    for label, module_path in STEPS:
        print(f"\n▶  {label}")
        ok, elapsed = run_step(label, module_path)
        status = "✓ OK" if ok else "✗ FAILED"
        print(f"   {status}  ({elapsed:.1f}s)")
        results.append((label, ok, elapsed))
        # Validation step failure is non-fatal — report it but continue
        if not ok and "leakage" not in label.lower():
            print(f"\n   Step failed. Check logs/pld_api_explorer.log for details.")
            break

    print("\n" + "=" * 65)
    print("Phase 4 Pipeline Summary")
    print("=" * 65)
    all_ok = True
    for label, ok, elapsed in results:
        status = "✓" if ok else "✗"
        print(f"  {status}  {label:<48}  {elapsed:.1f}s")
        if not ok:
            all_ok = False

    total = sum(e for _, _, e in results)
    print(f"\n  Total time: {total:.1f}s")

    try:
        import pandas as pd  # noqa: PLC0415
        from src.config import settings, get_project_root
        root = get_project_root()
        processed_dir = settings["paths"]["processed_dir"]

        scores = pd.read_csv(processed_dir / "candidate_site_scores_v2_internal.csv")
        sorted_s = scores.sort_values("planning_intelligence_score", ascending=False)
        score_min = int(sorted_s["planning_intelligence_score"].min())
        score_max = int(sorted_s["planning_intelligence_score"].max())
        top = sorted_s.iloc[0]

        private_used = priv_real.exists()
        warn_col = "pld_coverage_warning" if "pld_coverage_warning" in scores.columns else "coverage_warning"
        n_warned = int((scores.get(warn_col, pd.Series(dtype=str)).fillna("") != "").sum())

        print(f"\n  Input file used               : {'data/private/orion_candidate_sites.csv' if private_used else 'data/input/candidate_sites.csv'}")
        print(f"  Private Orion candidates used : {'YES' if private_used else 'NO'}")
        print(f"  Template file used            : NO (template is documentation only)")
        print(f"  Candidates processed          : {len(scores)}")
        print(f"  Score range (v2)              : {score_min} – {score_max}")
        print(f"  PLD coverage warnings         : {n_warned}")
        print(f"  Top candidate                 : {top['candidate_name']} — "
              f"{int(top['planning_intelligence_score'])}/100 ({top['score_label']})")
        print()

        print("  Score breakdown (v2):")
        for _, r in sorted_s.iterrows():
            warn = "  ⚠" if r.get("coverage_warning") else ""
            print(f"    {r['candidate_name'][:36]:<36}  Score={int(r['planning_intelligence_score']):>3}  "
                  f"[A={r['nearest_dc_score']:>2} B1={r['dc_density_1km_score']:>2} "
                  f"B2={r['dc_density_3km_score']:>2} B3={r['dc_density_5km_score']:>2} "
                  f"C={r['power_cooling_score']:>2} D={r['telecoms_fibre_score']:>2} "
                  f"E={r['active_recent_score']:>2} F={r['industrial_utility_score']:>2}]{warn}")

        int_dir = root / "reports" / "phase4_real_candidates" / "internal"
        san_dir = root / "reports" / "phase4_real_candidates" / "sanitised"
        print(f"\n  Internal outputs:")
        for f in sorted(int_dir.iterdir()):
            print(f"    {f.relative_to(root)}")
        print(f"\n  Sanitised outputs:")
        for f in sorted(san_dir.iterdir()):
            print(f"    {f.relative_to(root)}")

    except Exception as exc:
        print(f"  (Summary display error: {exc})")

    validation_ok = all(ok for label, ok, _ in results if "leakage" in label.lower())
    print(f"\n  Sanitised leakage validation: {'✓ PASSED' if validation_ok else '✗ FAILED — review output above'}")
    print(f"\n  {'Phase 4 complete.' if all_ok else 'Phase 4 completed with warnings.'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
