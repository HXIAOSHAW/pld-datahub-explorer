"""
scripts/06_export_report.py
-----------------------------
Generate the final PLD API Exploration Report markdown document.
Reads all processed CSVs and writes reports/PLD_API_Exploration_Report.md.
"""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings, get_project_root
from src.io_utils import load_csv, safe_write_text, ensure_dir
from src.report_writer import build_report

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


def main() -> int:
    log.info("=== 06_export_report.py: Report generation ===")
    processed_dir = settings["paths"]["processed_dir"]
    reports_dir = settings["paths"]["reports_dir"]

    index_df = load_csv(processed_dir / "index_field_summary.csv")
    apps_df = load_csv(processed_dir / "applications_sample_flat.csv")
    dc_df = load_csv(processed_dir / "datacentre_keyword_results.csv")
    borough_counts_df = load_csv(processed_dir / "borough_signal_counts.csv")
    top_records_df = load_csv(processed_dir / "top_relevant_records.csv")
    kw_summary_df = load_csv(processed_dir / "keyword_group_summary.csv")

    log.info(
        f"Loaded CSVs — index:{len(index_df)} apps:{len(apps_df)} "
        f"dc:{len(dc_df)} borough_counts:{len(borough_counts_df)} "
        f"top:{len(top_records_df)} kw_summary:{len(kw_summary_df)}"
    )

    report_text = build_report(
        index_df=index_df,
        apps_df=apps_df,
        dc_df=dc_df,
        borough_counts_df=borough_counts_df,
        top_records_df=top_records_df,
        kw_summary_df=kw_summary_df,
    )

    out_path = reports_dir / "PLD_API_Exploration_Report.md"
    safe_write_text(out_path, report_text)

    line_count = len(report_text.splitlines())
    log.info(f"Report saved: {out_path} ({line_count} lines)")

    print(f"\n--- Report Generated ---")
    print(f"  Path : {out_path}")
    print(f"  Lines: {line_count}")
    log.info("=== 06_export_report.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
