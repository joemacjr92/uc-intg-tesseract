"""Fixed aspect-ratio choices and parsing for Tesseract VP."""

import math
from collections.abc import Mapping
from typing import Any

ASPECT_RATIO_VALUES = {
    "Auto": 0.0,
    "1.78": 1.78,
    "1.85": 1.85,
    "2.00": 2.0,
    "2.20": 2.2,
    "2.39": 2.39,
    "2.76": 2.76,
}
ASPECT_RATIO_OPTIONS = list(ASPECT_RATIO_VALUES)


def parse_aspect_force(response: Any) -> float | None:
    """Read params.aspect_force from a /api/status response."""
    if not isinstance(response, Mapping):
        return None
    params = response.get("params")
    if not isinstance(params, Mapping):
        return None
    value = params.get("aspect_force")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def aspect_ratio_option(value: float | None) -> str:
    """Return the UC option matching a numeric API value, or empty if unknown."""
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)):
        return ""
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError):
        return ""
    if not math.isfinite(number):
        return ""
    for label, api_value in ASPECT_RATIO_VALUES.items():
        if math.isclose(number, api_value, rel_tol=0, abs_tol=1e-6):
            return label
    return ""
