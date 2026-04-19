"""Confluence client — reads pages and search results via REST API v2.

Uses the same auth (email + API token) as the Jira client since both are
Atlassian Cloud products on the same domain.
"""

from __future__ import annotations

from typing import Any

import requests
from requests.auth import HTTPBasicAuth


class ConfluenceClient:
    """READ-ONLY Confluence API client."""

    API_V2 = "/api/v2"

    def __init__(self, base_url: str, email: str, api_token: str):
        self.base_url = base_url.rstrip("/")
        self._session = requests.Session()
        self._session.auth = HTTPBasicAuth(email, api_token)
        self._session.headers.update({"Accept": "application/json"})

    def search(
        self,
        cql: str,
        *,
        limit: int = 25,
    ) -> list[dict[str, Any]]:
        """Run a CQL search and return page summaries."""
        resp = self._session.get(
            f"{self.base_url}/wiki/rest/api/content/search",
            params={"cql": cql, "limit": limit},
        )
        resp.raise_for_status()
        data = resp.json()
        return [
            {
                "id": r["id"],
                "title": r.get("title", ""),
                "type": r.get("type", ""),
                "status": r.get("status", ""),
                "_links": r.get("_links", {}),
            }
            for r in data.get("results", [])
        ]

    def get_page(
        self,
        page_id: str,
        *,
        expand_body: bool = True,
    ) -> dict[str, Any]:
        """Fetch a single page by ID. Returns title, body (storage format), and metadata."""
        params: dict[str, str] = {}
        if expand_body:
            params["body-format"] = "storage"

        resp = self._session.get(
            f"{self.base_url}{self.API_V2}/pages/{page_id}",
            params=params,
        )
        resp.raise_for_status()
        data = resp.json()

        body_content = ""
        if expand_body:
            body_content = (data.get("body", {}).get("storage", {}).get("value", ""))

        return {
            "id": data.get("id", page_id),
            "title": data.get("title", ""),
            "status": data.get("status", ""),
            "body": body_content,
            "version": data.get("version", {}).get("number"),
            "spaceId": data.get("spaceId"),
        }

    def get_pages_by_label(
        self,
        label: str,
        space_key: str | None = None,
        *,
        limit: int = 25,
    ) -> list[dict[str, Any]]:
        """Find pages with a specific label, optionally scoped to a space."""
        cql = f'label = "{label}"'
        if space_key:
            cql += f' AND space = "{space_key}"'
        return self.search(cql, limit=limit)

    def list_pages_in_space(
        self,
        space_key: str,
        label: str | None = None,
        *,
        limit: int = 25,
    ) -> list[dict[str, Any]]:
        """List pages in a Confluence space, optionally filtered by label."""
        cql = f'space = "{space_key}" AND type = "page"'
        if label:
            cql += f' AND label = "{label}"'
        return self.search(cql, limit=limit)

    def get_recently_modified(
        self,
        space_key: str,
        days: int = 7,
        *,
        limit: int = 25,
    ) -> list[dict[str, Any]]:
        """Get pages modified in the last N days within a space."""
        cql = (
            f'space = "{space_key}" AND type = "page" '
            f'AND lastModified >= now("-{days}d")'
        )
        return self.search(cql, limit=limit)
