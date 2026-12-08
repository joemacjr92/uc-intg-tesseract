"""Validation helpers for Tesseract source-category profile mappings."""

from typing import Any

PROFILE_CATEGORIES = ("game", "hdmi", "film", "video", "sdr")


def parse_profiles(response: Any) -> dict[str, str]:
    """Parse the documented /api/profiles map into all supported categories."""
    if not isinstance(response, dict):
        raise ValueError("profiles response must be an object")
    mapping = response.get("map")
    if not isinstance(mapping, dict):
        raise ValueError("profiles response is missing its map object")

    result: dict[str, str] = {}
    for category in PROFILE_CATEGORIES:
        value = mapping.get(category, "")
        if not isinstance(value, str):
            raise ValueError(f"profile mapping for {category} must be a string")
        result[category] = value.strip()
    return result
