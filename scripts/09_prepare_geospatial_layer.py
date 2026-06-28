"""
scripts/09_prepare_geospatial_layer.py
----------------------------------------
Phase 2: Prepare validated records for future geospatial analysis.

Extracts or derives latitude/longitude from available fields:
  1. centroid_lat / centroid_lon  (confirmed from Phase 1 — 100% present)
  2. Parses wgs84_polygon centroid from geometry_type + raw if needed
  3. Falls back to postcode / site_address for records with missing coords

Assigns geospatial_readiness:
  ready_with_coordinates       - valid lat/lon available
  postcode_geocoding_needed    - no coords but postcode present
  address_geocoding_needed     - no coords, no postcode, but address present
  insufficient_location_data   - no usable location information

Output: data/processed/pld_geospatial_ready_records.csv
"""

import json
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

OUTPUT_COLS = [
    "id", "lpa_name", "lpa_app_no", "site_name",
    "site_address",        # derived: street_name + site_number + postcode
    "postcode",
    "centroid_lat", "centroid_lon",
    "centroid_easting", "centroid_northing",
    "signal_category", "signal_confidence",
    "description", "decision", "status",
    "valid_date", "decision_date",
    "url_planning_app",
    "geospatial_readiness",
    # Carry-through for downstream use
    "lpa_app_no", "application_type", "relevance_score", "relevance_label",
    "matched_groups", "reason_for_classification", "needs_manual_review",
    "data_source",
]


def _try_float(val) -> float | None:
    try:
        f = float(val)
        return f if -90 <= f <= 90 or -180 <= f <= 180 else None  # broad sanity check
    except (TypeError, ValueError):
        return None


def _derive_site_address(row: pd.Series) -> str:
    parts = []
    for col in ["site_number", "street_name", "secondary_street_name", "locality", "postcode"]:
        v = row.get(col)
        if v and not (isinstance(v, float)):
            parts.append(str(v).strip())
    return ", ".join(p for p in parts if p)


def geospatial_readiness(lat, lon, postcode, site_address: str) -> str:
    if lat is not None and lon is not None:
        return "ready_with_coordinates"
    if postcode and not isinstance(postcode, float) and str(postcode).strip():
        return "postcode_geocoding_needed"
    if site_address.strip():
        return "address_geocoding_needed"
    return "insufficient_location_data"


def process_row(row: pd.Series) -> pd.Series:
    lat = _try_float(row.get("centroid_lat"))
    lon = _try_float(row.get("centroid_lon"))

    # If centroid fields failed, try to extract from geometry_type / raw polygon
    # (In Phase 1 all 797 records have centroid_lat/lon so this is a safety net)
    if lat is None or lon is None:
        geo_raw = row.get("wgs84_polygon") or row.get("geometry")
        if geo_raw and not isinstance(geo_raw, float):
            try:
                geo = json.loads(str(geo_raw)) if isinstance(geo_raw, str) else geo_raw
                coords = geo.get("coordinates", [])
                if geo.get("type") == "Point" and len(coords) >= 2:
                    lon, lat = float(coords[0]), float(coords[1])
                elif geo.get("type") in ("Polygon", "MultiPolygon") and coords:
                    # Take centroid of first ring
                    ring = coords[0] if geo["type"] == "Polygon" else coords[0][0]
                    lon = sum(c[0] for c in ring) / len(ring)
                    lat = sum(c[1] for c in ring) / len(ring)
            except Exception:
                pass

    postcode = row.get("postcode")
    site_address = _derive_site_address(row)
    readiness = geospatial_readiness(lat, lon, postcode, site_address)

    row = row.copy()
    row["centroid_lat"] = lat
    row["centroid_lon"] = lon
    row["site_address"] = site_address
    row["geospatial_readiness"] = readiness
    return row


def main() -> int:
    log.info("=== 09_prepare_geospatial_layer.py: Geospatial prep ===")
    processed_dir = settings["paths"]["processed_dir"]

    validated = load_csv(processed_dir / "validated_signal_records.csv")
    if validated.empty:
        log.error("validated_signal_records.csv not found. Run script 07 first.")
        return 1

    log.info(f"Loaded {len(validated)} validated records")

    processed = validated.apply(process_row, axis=1)

    # Select output columns (gracefully handle missing ones)
    final_cols = list(dict.fromkeys(OUTPUT_COLS))  # dedupe while preserving order
    avail_cols = [c for c in final_cols if c in processed.columns]
    # Add any missing output cols as empty
    for c in final_cols:
        if c not in processed.columns:
            processed[c] = None
    result = processed[final_cols].copy()

    out = save_csv(result, processed_dir / "pld_geospatial_ready_records.csv")

    # Report
    readiness_counts = result["geospatial_readiness"].value_counts()
    print(f"\n--- Geospatial Readiness Summary ---")
    print(f"  Total records: {len(result)}")
    for status, cnt in readiness_counts.items():
        pct = 100 * cnt / len(result)
        print(f"  {status:<35} {cnt:>4}  ({pct:.0f}%)")

    coord_count = int(readiness_counts.get("ready_with_coordinates", 0))
    log.info(f"Records with coordinates: {coord_count}/{len(result)}")
    print(f"\n  Output: {out}")

    log.info("=== 09_prepare_geospatial_layer.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
