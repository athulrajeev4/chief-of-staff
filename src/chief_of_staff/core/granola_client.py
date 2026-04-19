"""Granola API client — READ-ONLY. Fetches meeting notes and transcripts.

Uses the Personal API (Business plan). Docs: https://docs.granola.ai/introduction
"""

from __future__ import annotations

from datetime import datetime, timezone, timedelta

import requests


API_BASE = "https://public-api.granola.ai"


class GranolaClient:
    def __init__(self, api_key: str):
        self._session = requests.Session()
        self._session.headers.update({
            "Authorization": f"Bearer {api_key}",
        })

    def list_notes(
        self,
        *,
        created_after: str | None = None,
        created_before: str | None = None,
        updated_after: str | None = None,
        cursor: str | None = None,
        page_size: int | None = None,
    ) -> dict:
        params: dict[str, str | int] = {}
        if created_after:
            params["created_after"] = created_after
        if created_before:
            params["created_before"] = created_before
        if updated_after:
            params["updated_after"] = updated_after
        if cursor:
            params["cursor"] = cursor
        if page_size is not None:
            params["page_size"] = page_size

        resp = self._session.get(f"{API_BASE}/v1/notes", params=params)
        resp.raise_for_status()
        return resp.json()

    def list_all_notes(
        self,
        *,
        created_after: str | None = None,
        created_before: str | None = None,
        updated_after: str | None = None,
    ) -> list[dict]:
        """Paginate through all notes matching the filters."""
        all_notes: list[dict] = []
        cursor = None

        while True:
            result = self.list_notes(
                created_after=created_after,
                created_before=created_before,
                updated_after=updated_after,
                cursor=cursor,
            )
            all_notes.extend(result["notes"])
            if not result["hasMore"]:
                break
            cursor = result["cursor"]

        return all_notes

    def get_note(self, note_id: str, *, include_transcript: bool = False) -> dict:
        params: dict[str, str] = {}
        if include_transcript:
            params["include"] = "transcript"

        resp = self._session.get(f"{API_BASE}/v1/notes/{note_id}", params=params)
        resp.raise_for_status()
        return resp.json()

    def fetch_recent_meetings(self, *, hours: int = 24) -> list[dict]:
        """Convenience: fetch notes from the last N hours, return simplified dicts."""
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        cutoff_str = cutoff.strftime("%Y-%m-%dT%H:%M:%SZ")

        raw_notes = self.list_all_notes(created_after=cutoff_str)

        return [
            {
                "id": n["id"],
                "title": n["title"],
                "owner_name": n["owner"]["name"],
                "owner_email": n["owner"]["email"],
                "created_at": n["created_at"],
                "updated_at": n["updated_at"],
            }
            for n in raw_notes
        ]
