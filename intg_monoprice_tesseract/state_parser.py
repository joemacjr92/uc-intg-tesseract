"""Conservative response validation without assumptions about device fields."""

from copy import deepcopy
from typing import Any

from intg_monoprice_tesseract.state import TesseractState


def parse_status(payload: Any) -> TesseractState:
    """Validate only the outer status shape; field mapping comes later."""
    if not isinstance(payload, dict):
        raise ValueError("Tesseract status response must be a JSON object")
    return TesseractState(raw_status=deepcopy(payload))
