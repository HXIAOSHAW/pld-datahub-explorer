"""
src/config.py
-------------
Centralised configuration loader for the PLD Datahub Explorer project.

Load priority:
  1. config/pld_api_connection.yaml  (base config)
  2. .env                            (.env values override YAML)

Usage:
    from src.config import settings, get_project_root, load_query_templates

    base_url = settings["api"]["base_url"]
    headers  = settings["api"]["headers"]
"""

from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

log = logging.getLogger(__name__)


def get_project_root() -> Path:
    """Return the project root directory (parent of src/)."""
    return Path(__file__).parent.parent.resolve()


def get_raw_dir() -> Path:
    return get_project_root() / "data" / "raw"


def get_processed_dir() -> Path:
    return get_project_root() / "data" / "processed"


def get_reports_dir() -> Path:
    return get_project_root() / "reports"


def get_logs_dir() -> Path:
    return get_project_root() / "logs"


def get_docs_dir() -> Path:
    return get_project_root() / "docs"


def get_config_dir() -> Path:
    return get_project_root() / "config"


# ---------------------------------------------------------------------------
# Internal loaders
# ---------------------------------------------------------------------------

def _load_yaml_config() -> dict:
    path = get_config_dir() / "pld_api_connection.yaml"
    if not path.exists():
        print(f"[config] ERROR: YAML config not found: {path}", file=sys.stderr)
        return {}
    try:
        with path.open(encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except yaml.YAMLError as exc:
        print(f"[config] ERROR: Invalid YAML in {path}: {exc}", file=sys.stderr)
        return {}


def _build_settings() -> dict[str, Any]:
    """
    Build the canonical settings dict.
    YAML values are loaded first; .env values override specific fields.
    """
    load_dotenv(get_project_root() / ".env", override=True)

    yaml_cfg = _load_yaml_config()
    api_section = yaml_cfg.get("api", {})
    req_defaults = api_section.get("request_defaults", {})
    raw_headers = api_section.get("required_headers", [])

    # Base values from YAML
    base_url = api_section.get("base_url", "https://planningdata.london.gov.uk/api-guest").rstrip("/")
    timeout = float(req_defaults.get("timeout_seconds", 30))
    sleep = float(req_defaults.get("sleep_between_requests_seconds", 0.5))
    max_results = int(req_defaults.get("max_results_per_query", 50))

    # Build headers from YAML list
    headers: dict[str, str] = {}
    for h in raw_headers:
        if isinstance(h, dict) and "key" in h and "value" in h:
            headers[h["key"]] = h["value"]
    # Always include Content-Type (added per-request for POST in the client)
    if "Content-Type" not in headers:
        headers["Content-Type"] = "application/json"

    # .env overrides
    if os.getenv("PLD_API_BASE"):
        base_url = os.environ["PLD_API_BASE"].rstrip("/")
    if os.getenv("PLD_API_HEADER_KEY") and os.getenv("PLD_API_HEADER_VALUE"):
        key = os.environ["PLD_API_HEADER_KEY"]
        val = os.environ["PLD_API_HEADER_VALUE"]
        # Remove old key if the name changed, add new one
        headers = {k: v for k, v in headers.items() if k != "X-API-AllowRequest"}
        headers[key] = val
        headers["Content-Type"] = "application/json"
    if os.getenv("REQUEST_SLEEP_SECONDS"):
        sleep = float(os.environ["REQUEST_SLEEP_SECONDS"])
    if os.getenv("OUTPUT_DIR"):
        raw_out = Path(os.environ["OUTPUT_DIR"])
        output_dir = raw_out if raw_out.is_absolute() else get_project_root() / raw_out
    else:
        output_dir = get_project_root() / "data"

    # Indices from YAML
    indices = [i["name"] for i in yaml_cfg.get("indices", [])]
    primary_indices = [
        i["name"] for i in yaml_cfg.get("indices", [])
        if i.get("primary_for_orion_exploration")
    ]

    # Source document path
    src_doc_rel = api_section.get("source_document", {}).get("file", "")
    source_document = get_project_root() / src_doc_rel if src_doc_rel else None

    return {
        "api": {
            "base_url": base_url,
            "headers": headers,
            "timeout_seconds": timeout,
            "sleep_seconds": sleep,
            "max_results": max_results,
            "indices": indices,
            "primary_indices": primary_indices,
            "source_document": source_document,
        },
        "paths": {
            "project_root": get_project_root(),
            "raw_dir": output_dir / "raw",
            "processed_dir": output_dir / "processed",
            "reports_dir": get_reports_dir(),
            "logs_dir": get_logs_dir(),
            "config_dir": get_config_dir(),
            "docs_dir": get_docs_dir(),
        },
        "_raw_yaml": yaml_cfg,
    }


# Singleton — built once on import
settings: dict[str, Any] = _build_settings()


# ---------------------------------------------------------------------------
# Convenience accessors
# ---------------------------------------------------------------------------

def load_query_templates() -> dict[str, Any]:
    """Load config/pld_query_templates.json. Returns {} on failure."""
    path = get_config_dir() / "pld_query_templates.json"
    if not path.exists():
        log.warning(f"Query templates file not found: {path}")
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        log.warning(f"Could not load query templates: {exc}")
        return {}


def get_query_template(template_name: str) -> dict[str, Any] | None:
    """Return a single named template body dict, or None if missing."""
    templates = load_query_templates()
    return templates.get("templates", {}).get(template_name)


def load_keywords() -> dict[str, Any]:
    """Load config/keywords.yaml. Returns {} on failure."""
    path = get_config_dir() / "keywords.yaml"
    if not path.exists():
        log.warning(f"keywords.yaml not found: {path}")
        return {}
    try:
        with path.open(encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except Exception as exc:
        log.warning(f"Could not load keywords.yaml: {exc}")
        return {}


def load_boroughs() -> list[str]:
    """Load config/boroughs.yaml. Returns default list on failure."""
    path = get_config_dir() / "boroughs.yaml"
    _defaults = [
        "Newham", "Tower Hamlets", "Ealing", "Hillingdon", "Hounslow",
        "Brent", "Camden", "City of London", "Enfield", "Barking and Dagenham",
        "Greenwich", "Southwark", "Islington",
    ]
    if not path.exists():
        log.warning(f"boroughs.yaml not found, using defaults")
        return _defaults
    try:
        with path.open(encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return data.get("boroughs", _defaults)
    except Exception as exc:
        log.warning(f"Could not load boroughs.yaml: {exc}")
        return _defaults


def validate() -> tuple[bool, list[str]]:
    """
    Validate that all required config and files are in place.
    Returns (ok: bool, issues: list[str]).
    """
    issues: list[str] = []

    # Required files
    required_files = [
        get_config_dir() / "pld_api_connection.yaml",
        get_config_dir() / "pld_query_templates.json",
        get_config_dir() / "keywords.yaml",
        get_config_dir() / "boroughs.yaml",
        get_docs_dir() / "API_QUICKSTART.md",
        get_docs_dir() / "source" / "planninglondondatahub_api_connection_technical_documentation_v1.pdf",
    ]
    for p in required_files:
        if not p.exists():
            issues.append(f"Missing file: {p.relative_to(get_project_root())}")

    # Required settings
    if not settings["api"]["base_url"]:
        issues.append("api.base_url is empty")
    if not settings["api"]["headers"]:
        issues.append("api.headers is empty")
    if not settings["api"]["indices"]:
        issues.append("api.indices list is empty")

    # Required output directories
    for d in ["raw_dir", "processed_dir", "reports_dir", "logs_dir"]:
        path = settings["paths"][d]
        path.mkdir(parents=True, exist_ok=True)

    return len(issues) == 0, issues
