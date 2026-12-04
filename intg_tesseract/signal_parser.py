"""Validation and mapping for Tesseract /api/info signal responses."""

from copy import deepcopy
from typing import Any

from intg_tesseract.signal_state import (
    InputSignalState,
    OutputSignalState,
    SignalValue,
    TesseractSignalState,
)

INPUT_FIELDS = (
    "width",
    "height",
    "fps",
    "codec",
    "decoder",
    "hdr",
    "fel",
    "process",
    "file",
    "colour",
    "gamut",
)

OUTPUT_FIELDS = (
    "width",
    "height",
    "hz",
    "vic",
    "tmds_mhz",
    "trim",
    "mode",
    "format",
    "signal",
    "pq_sink",
    "colour",
    "gamut",
    "map",
    "label",
)


def _parse_scalar_fields(section: dict[str, Any], fields: tuple[str, ...], section_name: str) -> dict[str, SignalValue]:
    """Validate known scalar fields while leaving unknown API additions untouched."""
    values: dict[str, SignalValue] = {}
    for field in fields:
        value = section.get(field)
        if value is not None and (
            isinstance(value, bool) is False and not isinstance(value, (str, int, float))
        ):
            raise ValueError(
                f"Tesseract /api/info {section_name}.{field} must be a scalar value"
            )
        values[field] = value
    return values


def parse_info(payload: Any) -> TesseractSignalState:
    """Parse the input/output signal sections from a /api/info response.

    The API's observed scalar types are retained rather than coerced. Missing and
    null fields remain unknown, and the complete original response is preserved.
    """
    if not isinstance(payload, dict):
        raise ValueError("Tesseract info response must be a JSON object")

    input_section = payload.get("input")
    output_section = payload.get("output")
    if not isinstance(input_section, dict):
        raise ValueError("Tesseract /api/info input section must be a JSON object")
    if not isinstance(output_section, dict):
        raise ValueError("Tesseract /api/info output section must be a JSON object")

    input_values = _parse_scalar_fields(input_section, INPUT_FIELDS, "input")
    output_values = _parse_scalar_fields(output_section, OUTPUT_FIELDS, "output")

    hdcp = output_section.get("hdcp")
    if hdcp is not None and not isinstance(hdcp, dict):
        raise ValueError("Tesseract /api/info output.hdcp must be a JSON object")

    output_values["hdcp"] = deepcopy(hdcp)
    top_values = _parse_scalar_fields(payload, ("playing", "last", "md_frames"), "root")

    return TesseractSignalState(
        input=InputSignalState(**input_values),
        output=OutputSignalState(**output_values),
        **top_values,
        raw_info=deepcopy(payload),
    )
