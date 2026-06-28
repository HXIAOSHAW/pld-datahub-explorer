"""
src/pld_client.py
-----------------
Reusable Planning London Datahub API client.

Reads all connection settings from src.config.
Does not hardcode the API base URL or auth header.

Usage:
    from src.pld_client import PLDClient

    client = PLDClient()
    result = client.search("applications", {"size": 1, "query": {"match_all": {}}})
    record = client.get_source("applications", "Newham-701491")
"""

from __future__ import annotations

import logging
import time
from typing import Any

import requests

from src.config import settings

log = logging.getLogger(__name__)


class PLDClient:
    """
    Thin, well-behaved HTTP client for the Planning London Datahub
    Elasticsearch API.
    """

    MAX_RETRIES = 3
    RETRY_BACKOFF = 2.0  # seconds between retries

    def __init__(self) -> None:
        api = settings["api"]
        self.base_url: str = api["base_url"].rstrip("/")
        self._headers: dict[str, str] = dict(api["headers"])
        self.timeout: float = api["timeout_seconds"]
        self.sleep: float = api["sleep_seconds"]

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def search(self, index: str, body: dict[str, Any]) -> dict[str, Any] | None:
        """POST /{index}/_search with the given body."""
        url = f"{self.base_url}/{index}/_search"
        headers = {**self._headers, "Content-Type": "application/json"}
        return self._post(url, headers, body, context=f"search:{index}")

    def get_source(self, index: str, doc_id: str) -> dict[str, Any] | None:
        """GET /{index}/_source/{doc_id}"""
        url = f"{self.base_url}/{index}/_source/{doc_id}"
        headers = {k: v for k, v in self._headers.items() if k != "Content-Type"}
        return self._get(url, headers, context=f"get_source:{index}/{doc_id}")

    def probe_index(self, index: str) -> dict[str, Any] | None:
        """Send match_all size=1 and return the raw Elasticsearch response."""
        return self.search(index, {"size": 1, "query": {"match_all": {}}})

    def get_mapping(self, index: str) -> dict[str, Any] | None:
        """GET /{index}/_mapping — returns field mapping if available."""
        url = f"{self.base_url}/{index}/_mapping"
        headers = {k: v for k, v in self._headers.items() if k != "Content-Type"}
        return self._get(url, headers, context=f"get_mapping:{index}")

    # ------------------------------------------------------------------
    # Private HTTP helpers
    # ------------------------------------------------------------------

    def _post(
        self,
        url: str,
        headers: dict[str, str],
        body: dict[str, Any],
        context: str = "",
    ) -> dict[str, Any] | None:
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                log.info(f"POST {url} [{context}] (attempt {attempt})")
                resp = requests.post(url, headers=headers, json=body, timeout=self.timeout)
                resp.raise_for_status()
                time.sleep(self.sleep)
                return resp.json()
            except requests.exceptions.HTTPError as exc:
                status = exc.response.status_code if exc.response is not None else "?"
                log.warning(f"HTTP {status} on {url} [{context}] attempt {attempt}: {exc}")
                if status in (400, 403, 404):
                    break  # non-retryable
            except requests.exceptions.RequestException as exc:
                log.warning(f"Request error [{context}] attempt {attempt}: {exc}")
            if attempt < self.MAX_RETRIES:
                time.sleep(self.RETRY_BACKOFF)
        log.error(f"All retries exhausted for {url} [{context}]")
        return None

    def _get(
        self,
        url: str,
        headers: dict[str, str],
        context: str = "",
    ) -> dict[str, Any] | None:
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                log.info(f"GET {url} [{context}] (attempt {attempt})")
                resp = requests.get(url, headers=headers, timeout=self.timeout)
                resp.raise_for_status()
                time.sleep(self.sleep)
                return resp.json()
            except requests.exceptions.HTTPError as exc:
                status = exc.response.status_code if exc.response is not None else "?"
                log.warning(f"HTTP {status} on {url} [{context}] attempt {attempt}: {exc}")
                if status in (400, 403, 404):
                    break
            except requests.exceptions.RequestException as exc:
                log.warning(f"Request error [{context}] attempt {attempt}: {exc}")
            if attempt < self.MAX_RETRIES:
                time.sleep(self.RETRY_BACKOFF)
        log.error(f"All retries exhausted for {url} [{context}]")
        return None
