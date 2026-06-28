"""
src/flatten.py
--------------
Flatten PLD Elasticsearch hits into tabular records.

Field names verified against actual API response (2026-05-27):
  description, lpa_name, lpa_app_no, application_type, application_type_full,
  site_name, street_name, secondary_street_name, site_number, postcode, locality,
  borough, ward, valid_date, decision_date, decision_target_date, decision,
  status, last_updated, last_synced, id, pp_id, uprn, centroid, wgs84_polygon,
  centroid_easting, centroid_northing, application_details, parking_details,
  development_type, url_planning_app, bo_system, appeal_status, appeal_decision,
  appeal_start_date, appeal_decision_date, actual_commencement_date,
  actual_completion_date, lapsed_date, cil_liability, subdivision_of_building,
  title_number, epc_number, decision_process, decision_agency, decision_conditions,
  date_building_work_started_under_previous_permission,
  date_building_work_completed_under_previous_permission,
  reference_no_of_permission_being_relied_on, last_updated_by, polygon
"""

from __future__ import annotations

import json
from typing import Any


def _safe(val: Any) -> Any:
    """Serialise lists/dicts to JSON strings; pass scalars through."""
    if val is None:
        return None
    if isinstance(val, (dict, list)):
        return json.dumps(val, ensure_ascii=False)
    return val


def _truncate(val: Any, max_len: int = 500) -> Any:
    """Truncate long strings to keep CSVs manageable."""
    if isinstance(val, str) and len(val) > max_len:
        return val[:max_len] + "…"
    return val


def flatten_application(hit: dict[str, Any]) -> dict[str, Any]:
    """
    Flatten one Elasticsearch hit from the applications index into a flat dict.
    Uses confirmed field names from the real API response.
    """
    src: dict[str, Any] = hit.get("_source", {}) or {}

    # --- Nested extraction ---
    app_details = src.get("application_details") or {}
    centroid = src.get("centroid") or {}
    wgs84 = src.get("wgs84_polygon") or {}

    row: dict[str, Any] = {
        # Identity
        "id": src.get("id") or hit.get("_id"),
        "pp_id": src.get("pp_id"),
        "uprn": src.get("uprn"),
        "lpa_app_no": src.get("lpa_app_no"),
        "lpa_name": src.get("lpa_name"),
        "borough": src.get("borough"),
        "ward": src.get("ward"),
        # Application classification
        "application_type": src.get("application_type"),
        "application_type_full": src.get("application_type_full"),
        "development_type": src.get("development_type"),
        # Description (PLD uses 'description', not 'development_description')
        "description": _truncate(src.get("description")),
        # Site / address
        "site_name": src.get("site_name"),
        "site_number": src.get("site_number"),
        "street_name": src.get("street_name"),
        "secondary_street_name": src.get("secondary_street_name"),
        "postcode": src.get("postcode"),
        "locality": src.get("locality"),
        # Dates
        "valid_date": src.get("valid_date"),
        "decision_date": src.get("decision_date"),
        "decision_target_date": src.get("decision_target_date"),
        "actual_commencement_date": src.get("actual_commencement_date"),
        "actual_completion_date": src.get("actual_completion_date"),
        "lapsed_date": src.get("lapsed_date"),
        # Outcomes
        "decision": src.get("decision"),
        "status": src.get("status"),
        "decision_process": src.get("decision_process"),
        "decision_agency": src.get("decision_agency"),
        # Updates
        "last_updated": src.get("last_updated"),
        "last_synced": src.get("last_synced"),
        "last_updated_by": src.get("last_updated_by"),
        # Appeal
        "appeal_status": src.get("appeal_status"),
        "appeal_decision": src.get("appeal_decision"),
        "appeal_start_date": src.get("appeal_start_date"),
        "appeal_decision_date": src.get("appeal_decision_date"),
        # Planning system
        "bo_system": src.get("bo_system"),
        "url_planning_app": src.get("url_planning_app"),
        "cil_liability": src.get("cil_liability"),
        # Geometry
        "centroid_lat": centroid.get("lat"),
        "centroid_lon": centroid.get("lon"),
        "centroid_easting": src.get("centroid_easting"),
        "centroid_northing": src.get("centroid_northing"),
        "geometry_type": wgs84.get("type"),
        # Nested application_details fields
        "total_gia_gained": app_details.get("total_gia_gained"),
        "lead_developer": app_details.get("lead_developer_company_name"),
        "no_additional_bedrooms": app_details.get("no_additional_bedrooms"),
        "no_additional_bathrooms": app_details.get("no_additional_bathrooms"),
    }

    # Pull any extra numeric / short-string fields from application_details
    skip_keys = set(row.keys()) | {"lead_developer_company_name"}
    for k, v in app_details.items():
        if k not in skip_keys and isinstance(v, (int, float, str, bool, type(None))):
            row[f"appdetails_{k}"] = v

    return row


def flatten_hits(hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Flatten a list of Elasticsearch hits."""
    rows = []
    for hit in hits:
        try:
            rows.append(flatten_application(hit))
        except Exception as exc:
            import logging
            logging.getLogger(__name__).warning(f"Could not flatten hit {hit.get('_id')}: {exc}")
    return rows


def hits_from_response(response: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract the hits list from an Elasticsearch search response."""
    return (response or {}).get("hits", {}).get("hits", [])


def total_from_response(response: dict[str, Any]) -> int:
    """Extract total hit count from an Elasticsearch search response."""
    total = (response or {}).get("hits", {}).get("total", 0)
    if isinstance(total, dict):
        return total.get("value", 0)
    return int(total or 0)
