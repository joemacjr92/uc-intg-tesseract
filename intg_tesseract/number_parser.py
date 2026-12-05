"""Parse current tone-mapping number values and API limits."""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from intg_tesseract.number_specs import NUMBER_CONTROL_SPECS


@dataclass(frozen=True)
class NumberControlState:
    """One user-facing control value and its live range."""

    value: float
    minimum: float
    maximum: float


def _finite_number(value: Any) -> float | None:
    """Return a finite numeric value, excluding booleans and numeric strings."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def parse_number_controls(response: Any) -> dict[str, NumberControlState]:
    """Extract supported controls from a GET /api/status response.

    Tesseract reports each API range as a two-element [minimum, maximum] list.
    Each control's scale and offset convert API units to Remote-facing units.
    Missing or invalid individual controls are omitted so one unsupported field
    does not prevent the other number entities from working.
    """
    if not isinstance(response, Mapping):
        raise ValueError("Tesseract /api/status response must be an object")

    params = response.get("params")
    limits = response.get("limits")
    if not isinstance(params, Mapping) or not isinstance(limits, Mapping):
        raise ValueError("Tesseract /api/status must contain params and limits objects")

    controls: dict[str, NumberControlState] = {}
    for control_id, spec in NUMBER_CONTROL_SPECS.items():
        api_key = spec["api_key"]
        value = _finite_number(params.get(api_key))
        bounds = limits.get(api_key)
        if value is None or not isinstance(bounds, (list, tuple)) or len(bounds) != 2:
            continue

        api_minimum = _finite_number(bounds[0])
        api_maximum = _finite_number(bounds[1])
        if api_minimum is None or api_maximum is None or api_minimum >= api_maximum:
            continue
        if not api_minimum <= value <= api_maximum:
            continue

        offset = spec["api_offset"]
        scale = spec["api_scale"]
        remote_bounds = sorted(
            ((api_minimum - offset) * scale, (api_maximum - offset) * scale)
        )
        controls[control_id] = NumberControlState(
            value=round((value - offset) * scale, spec["decimals"]),
            minimum=remote_bounds[0],
            maximum=remote_bounds[1],
        )

    return controls
