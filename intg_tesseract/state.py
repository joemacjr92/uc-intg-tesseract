"""Typed playback state received from the Tesseract event API."""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class TesseractState:
    """Known playback fields plus the untouched source payload."""

    source: str | int | float | None = None
    playing: str | int | float | None = None
    hdr: str | int | float | None = None
    output: str | int | float | None = None
    aspect: str | int | float | None = None
    dtm: str | int | float | None = None
    res: str | int | float | None = None
    fps: str | int | float | None = None
    allm: str | int | float | None = None
    paused: str | int | float | None = None
    watching: str | int | float | None = None
    raw_status: dict[str, Any] = field(default_factory=dict)
