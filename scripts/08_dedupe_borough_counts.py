"""
scripts/08_dedupe_borough_counts.py
-------------------------------------
Phase 2: Recalculate borough-level signal counts from deduplicated,
classified records only.

Avoids inflated counts from:
- Repeated keyword group matches for the same record
- Elasticsearch 'total hits' which represents the full index count, not retrieved records
- Records appearing in both DC search and borough scan

Output: data/processed/borough_signal_counts_deduped.csv
"""

import logging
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

CATEGORIES = [
    "confirmed_data_centre",
    "likely_data_centre",
    "server_room_or_it_upgrade",
    "supporting_power_or_cooling",
    "telecoms_or_fibre",
    "generic_industrial",
    "noise_or_unclear",
]

CONFIDENCE_LEVELS = ["High", "Medium", "Low"]


def resolve_borough(row: pd.Series) -> str:
    """
    Determine the best borough label for a record.
    Priority: lpa_name > borough > borough_queried
    """
    for col in ["lpa_name", "borough", "borough_queried"]:
        val = row.get(col)
        if val and not (isinstance(val, float)):
            return str(val).strip()
    return "Unknown"


def main() -> int:
    log.info("=== 08_dedupe_borough_counts.py: Deduped borough counts ===")
    processed_dir = settings["paths"]["processed_dir"]

    validated = load_csv(processed_dir / "validated_signal_records.csv")
    if validated.empty:
        log.error("validated_signal_records.csv not found. Run script 07 first.")
        return 1

    log.info(f"Loaded {len(validated)} validated records")

    # Resolve best borough label
    validated["_resolved_borough"] = validated.apply(resolve_borough, axis=1)

    rows: list[dict] = []
    for borough, grp in validated.groupby("_resolved_borough"):
        row: dict = {
            "borough": borough,
            "unique_records": len(grp),
        }
        # Category counts
        cat_vc = grp["signal_category"].value_counts() if "signal_category" in grp.columns else {}
        for cat in CATEGORIES:
            row[f"{cat}_count"] = int(cat_vc.get(cat, 0))

        # Confidence counts
        conf_vc = grp["signal_confidence"].value_counts() if "signal_confidence" in grp.columns else {}
        for conf in CONFIDENCE_LEVELS:
            row[f"{conf.lower()}_confidence_count"] = int(conf_vc.get(conf, 0))

        # Convenience: high-value count (confirmed + likely)
        row["high_value_count"] = (
            row["confirmed_data_centre_count"] + row["likely_data_centre_count"]
        )
        rows.append(row)

    counts_df = pd.DataFrame(rows).sort_values("high_value_count", ascending=False)
    out = save_csv(counts_df, processed_dir / "borough_signal_counts_deduped.csv")

    print(f"\n--- Deduped Borough Signal Counts ---")
    print(f"  {'Borough':<28} {'Records':>7} {'Confirmed':>9} {'Likely':>7} {'High-Value':>10}")
    print(f"  {'-'*28} {'-'*7} {'-'*9} {'-'*7} {'-'*10}")
    for _, r in counts_df.iterrows():
        print(
            f"  {r['borough']:<28} {r['unique_records']:>7} "
            f"{r['confirmed_data_centre_count']:>9} {r['likely_data_centre_count']:>7} "
            f"{r['high_value_count']:>10}"
        )
    print(f"\n  Output: {out}")

    log.info("=== 08_dedupe_borough_counts.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
