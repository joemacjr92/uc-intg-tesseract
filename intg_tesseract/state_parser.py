"""Validation and mapping for Tesseract API state responses."""

from copy import deepcopy
from typing import Any

from intg_tesseract.state import TesseractState

EVENT_STATE_FIELDS = (
    "source",
    "playing",
    "hdr",
    "output",
    "aspect",
    "dtm",
    "res",
    "fps",
    "allm",
    "paused",
    "watching",
)


def parse_status(payload: Any) -> TesseractState:
    """Validate the outer /api/status shape without interpreting its settings."""
    if not isinstance(payload, dict):
        raise ValueError("Tesseract status response must be a JSON object")
    return TesseractState(raw_status=deepcopy(payload))


def parse_event_state(payload: Any) -> TesseractState:
    """Parse the documented consolidated playback state from /api/events."""
    if not isinstance(payload, dict):
        raise ValueError("Tesseract event state must be a JSON object")

    values: dict[str, Any] = {}
    for field in EVENT_STATE_FIELDS:
        value = payload.get(field)
        if value is not None and (
            isinstance(value, bool) or not isinstance(value, (str, int, float))
        ):
            raise ValueError(f"Tesseract event state field '{field}' must be a scalar value")
        values[field] = value

    return TesseractState(**values, raw_status=deepcopy(payload))
