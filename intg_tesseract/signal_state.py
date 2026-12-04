"""Typed source and output signal information from the Tesseract /api/info endpoint."""

from dataclasses import dataclass, field
from typing import Any

SignalValue = str | int | float | bool | None


@dataclass(frozen=True)
class InputSignalState:
    """Input-side signal metadata. Values retain the API's original scalar types."""

    width: SignalValue = None
    height: SignalValue = None
    fps: SignalValue = None
    codec: SignalValue = None
    decoder: SignalValue = None
    hdr: SignalValue = None
    fel: SignalValue = None
    process: SignalValue = None
    file: SignalValue = None
    colour: SignalValue = None
    gamut: SignalValue = None


@dataclass(frozen=True)
class OutputSignalState:
    """Output-side HDMI signal metadata, separate from the input signal."""

    width: SignalValue = None
    height: SignalValue = None
    hz: SignalValue = None
    vic: SignalValue = None
    tmds_mhz: SignalValue = None
    trim: SignalValue = None
    mode: SignalValue = None
    format: SignalValue = None
    signal: SignalValue = None
    pq_sink: SignalValue = None
    colour: SignalValue = None
    gamut: SignalValue = None
    map: SignalValue = None
    label: SignalValue = None
    hdcp: dict[str, Any] | None = None


@dataclass(frozen=True)
class TesseractSignalState:
    """Validated /api/info input and output sections plus the untouched response."""

    input: InputSignalState
    output: OutputSignalState
    playing: SignalValue = None
    last: SignalValue = None
    md_frames: SignalValue = None
    raw_info: dict[str, Any] = field(default_factory=dict)
