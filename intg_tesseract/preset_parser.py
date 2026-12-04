"""Validation helpers for saved Tesseract profiles."""

from typing import Any


def parse_presets(response: Any) -> list[str]:
    """Extract unique saved profile names from the documented presets response."""
    if not isinstance(response, dict):
        raise ValueError("presets response must be an object")

    presets = response.get("presets")
    if presets is None:
        raise ValueError("presets response is missing the presets collection")

    if isinstance(presets, dict):
        candidates = list(presets)
    elif isinstance(presets, list):
        candidates = []
        for item in presets:
            if isinstance(item, str):
                candidates.append(item)
            elif isinstance(item, dict):
                candidates.append(item.get("name"))
            else:
                raise ValueError("preset entries must be names or objects")
    else:
        raise ValueError("presets collection must be an array or object")

    names: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        if not isinstance(candidate, str):
            raise ValueError("each preset must have a string name")
        name = candidate.strip()
        if name and name not in seen:
            names.append(name)
            seen.add(name)
    return names
