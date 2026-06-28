"""
src/io_utils.py
---------------
File I/O utilities for the PLD explorer project.
All writes create parent directories automatically.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

log = logging.getLogger(__name__)


def ensure_dir(path: Path) -> Path:
    """Create directory (and parents) if it doesn't exist. Return the path."""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_json(data: Any, path: Path) -> Path:
    """Serialise data to JSON and write to path. Creates parent dirs."""
    path = Path(path)
    ensure_dir(path.parent)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    log.debug(f"Saved JSON: {path}")
    return path


def load_json(path: Path) -> Any:
    """Load and return parsed JSON from path. Returns None on failure."""
    path = Path(path)
    if not path.exists():
        log.warning(f"JSON file not found: {path}")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        log.warning(f"Could not parse JSON from {path}: {exc}")
        return None


def save_csv(df: pd.DataFrame, path: Path) -> Path:
    """Write DataFrame to CSV. Creates parent dirs."""
    path = Path(path)
    ensure_dir(path.parent)
    df.to_csv(path, index=False, encoding="utf-8")
    log.debug(f"Saved CSV ({len(df)} rows): {path}")
    return path


def safe_write_text(path: Path, text: str) -> Path:
    """Write text to file, creating parent directories."""
    path = Path(path)
    ensure_dir(path.parent)
    path.write_text(text, encoding="utf-8")
    log.debug(f"Wrote text file: {path}")
    return path


def timestamp(fmt: str = "%Y-%m-%dT%H:%M:%SZ") -> str:
    """Return current UTC timestamp as a string."""
    return datetime.now(tz=timezone.utc).strftime(fmt)


def load_csv(path: Path) -> pd.DataFrame:
    """Load CSV to DataFrame. Returns empty DataFrame on failure."""
    path = Path(path)
    if not path.exists():
        log.warning(f"CSV not found: {path}")
        return pd.DataFrame()
    try:
        return pd.read_csv(path, low_memory=False)
    except Exception as exc:
        log.warning(f"Could not load CSV {path}: {exc}")
        return pd.DataFrame()
