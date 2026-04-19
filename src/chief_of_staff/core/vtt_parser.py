"""Parse WebVTT transcript files into clean conversation text."""

import re

_TIMESTAMP_RE = re.compile(
    r"^\d{2}:\d{2}:\d{2}\.\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}\.\d{3}.*$"
)
_CUE_ID_RE = re.compile(r"^\d+$")
_HEADER_RE = re.compile(r"^WEBVTT\b.*$")


def parse_vtt(raw: str) -> str:
    """Strip VTT metadata (headers, timestamps, cue IDs) and return clean dialogue.

    Handles single files, concatenated files, and malformed input.
    Speaker labels (e.g. "Rahul:") are preserved.
    """
    if not raw or not raw.strip():
        return ""

    lines: list[str] = []
    for line in raw.splitlines():
        stripped = line.strip()

        if not stripped:
            continue
        if _HEADER_RE.match(stripped):
            continue
        if _TIMESTAMP_RE.match(stripped):
            continue
        if _CUE_ID_RE.match(stripped):
            continue

        lines.append(stripped)

    return "\n".join(lines)
