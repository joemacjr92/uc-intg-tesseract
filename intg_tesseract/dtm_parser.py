"""Validation for Tesseract DTM preset slot responses."""

from collections.abc import Mapping
from typing import Any


def parse_dtm_presets(response: Any) -> dict[int, str]:
    """Return the available DTM slot names keyed by their stable slot numbers."""
    if not isinstance(response, Mapping):
        raise ValueError("DTM preset response must be an object")

    slots = response.get("slots")
    if not isinstance(slots, list):
        raise ValueError("DTM preset response must contain a slots list")

    parsed: dict[int, str] = {}
    for item in slots:
        if not isinstance(item, Mapping):
            raise ValueError("Each DTM preset slot must be an object")
        slot = item.get("slot")
        if isinstance(slot, bool) or not isinstance(slot, int) or slot not in (1, 2, 3):
            raise ValueError(f"Invalid DTM preset slot: {slot!r}")
        if slot in parsed:
            raise ValueError(f"Duplicate DTM preset slot: {slot}")
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Invalid DTM preset name for slot {slot}: {name!r}")
        parsed[slot] = name

    return dict(sorted(parsed.items()))
