"""
src/scoring.py
--------------
Simple keyword-based relevance scoring for PLD planning records.

Loads keyword groups from config/keywords.yaml.
Scores each record against the text in the `description` field.

This is exploratory scoring for manual review prioritisation only.
It is not a feasibility assessment or site selection model.

Score thresholds:
  >= 5 : High    (direct data centre match)
   3-4 : Medium  (supporting infrastructure)
   1-2 : Low     (industrial/utility context)
     0 : None
"""

from __future__ import annotations

import logging
import re
from typing import Any

from src.config import load_keywords

log = logging.getLogger(__name__)

# Cache loaded keyword config
_KEYWORDS: dict[str, Any] | None = None


def _get_keywords() -> dict[str, Any]:
    global _KEYWORDS
    if _KEYWORDS is None:
        _KEYWORDS = load_keywords()
    return _KEYWORDS


def _relevance_label(score: int) -> str:
    if score >= 5:
        return "High"
    if score >= 3:
        return "Medium"
    if score >= 1:
        return "Low"
    return "None"


def _normalise(text: str | None) -> str:
    if not text:
        return ""
    return text.lower()


def score_record(record: dict[str, Any]) -> dict[str, Any]:
    """
    Add relevance scoring fields to a flat planning application record.

    Input fields used: description (primary), site_name (secondary).
    Adds: matched_terms, matched_groups, relevance_score, relevance_label.
    """
    kw_cfg = _get_keywords()

    # Combine description and site_name for matching
    text_parts = [
        _normalise(record.get("description")),
        _normalise(record.get("site_name")),
    ]
    search_text = " ".join(p for p in text_parts if p)

    total_score = 0
    matched_terms: list[str] = []
    matched_groups: list[str] = []

    for group_name, group_def in kw_cfg.items():
        weight = int(group_def.get("weight", 1))
        terms = group_def.get("terms", [])
        group_matched: list[str] = []

        for term in terms:
            # Strip surrounding quotes used in YAML for phrase terms
            clean = term.strip().strip("\"'")
            # Simple case-insensitive substring match (no regex needed)
            if clean.lower() in search_text:
                group_matched.append(clean)

        if group_matched:
            total_score += weight
            matched_terms.extend(group_matched)
            matched_groups.append(group_name)

    record["matched_terms"] = "; ".join(sorted(set(matched_terms))) if matched_terms else ""
    record["matched_groups"] = "; ".join(sorted(set(matched_groups))) if matched_groups else ""
    record["relevance_score"] = total_score
    record["relevance_label"] = _relevance_label(total_score)
    return record


def score_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Score a list of flat planning application records in place."""
    return [score_record(dict(r)) for r in records]


def build_group_query_string(group_name: str) -> str | None:
    """
    Build an Elasticsearch query_string value for a named keyword group.
    Returns None if the group is not found.
    """
    kw_cfg = _get_keywords()
    group = kw_cfg.get(group_name)
    if not group:
        return None
    terms = group.get("terms", [])
    # Each term is already quoted in YAML where needed; join with OR
    parts = [t.strip() if t.strip().startswith('"') else t.strip() for t in terms]
    return " OR ".join(parts)


def build_combined_query_string() -> str:
    """Build a single query_string combining all keyword groups."""
    kw_cfg = _get_keywords()
    all_parts: list[str] = []
    for group in kw_cfg.values():
        for term in group.get("terms", []):
            t = term.strip()
            if t not in all_parts:
                all_parts.append(t)
    return " OR ".join(all_parts)
