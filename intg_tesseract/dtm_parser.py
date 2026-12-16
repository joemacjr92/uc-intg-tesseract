"""Validation for Tesseract DTM preset slot responses."""

from collections.abc import Mapping
from typing import Any


def parse_dtm_presets(response: Any) -> list[int]:
    """Return the available DTM slot numbers from /api/dtm-presets.

    Slot names are intentionally not used for entity identity: the Remote
    exposes three stable, numbered recall actions.
    """
    if not isinstance(response, Mapping):
        raise ValueError("DTM preset response must be an object")

    slots = response.get("slots")
    if not isinstance(slots, list):
        raise ValueError("DTM preset response must contain a slots list")

    parsed: list[int] = []
    for item in slots:
        if not isinstance(item, Mapping):
            raise ValueError("Each DTM preset slot must be an object")
        slot = item.get("slot")
        if isinstance(slot, bool) or not isinstance(slot, int) or slot not in (1, 2, 3):
            raise ValueError(f"Invalid DTM preset slot: {slot!r}")
        if slot in parsed:
            raise ValueError(f"Duplicate DTM preset slot: {slot}")
        parsed.append(slot)

    return sorted(parsed)
