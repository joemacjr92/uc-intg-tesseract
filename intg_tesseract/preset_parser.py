"""Validation helpers for saved Tesseract presets."""

from collections.abc import Mapping
from typing import Any


def parse_preset_settings(response: Any) -> dict[str, dict[str, Any]]:
    """Return each saved preset's complete settings dictionary."""
    if not isinstance(response, Mapping):
        raise ValueError("presets response must be an object")

    presets = response.get("presets")
    if not isinstance(presets, list):
        raise ValueError("presets response must contain a presets array")

    result: dict[str, dict[str, Any]] = {}
    for item in presets:
        if not isinstance(item, Mapping):
            raise ValueError("preset entries must be objects containing name and params")
        name = item.get("name")
        params = item.get("params")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("each preset must have a non-empty string name")
        if not isinstance(params, Mapping):
            raise ValueError(f"preset {name!r} is missing its params object")
        result[name.strip()] = dict(params)
    return result


def parse_presets(response: Any) -> list[str]:
    """Extract unique saved preset names from the documented presets response."""
    if not isinstance(response, Mapping):
        raise ValueError("presets response must be an object")

    presets = response.get("presets")
    if presets is None:
        raise ValueError("presets response is missing the presets collection")

    if isinstance(presets, Mapping):
        candidates = list(presets)
    elif isinstance(presets, list):
        candidates = []
        for item in presets:
            if isinstance(item, str):
                candidates.append(item)
            elif isinstance(item, Mapping):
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
