"""Raw state container pending confirmation of the device schema."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class TesseractState:
    """A validated JSON object returned by the device."""

    raw_status: dict[str, Any]
