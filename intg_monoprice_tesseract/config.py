"""Validated Tesseract connection configuration."""

from dataclasses import dataclass

DEFAULT_PORT = 8090


@dataclass
class TesseractConfig:
    """Connection details persisted by the integration runtime."""

    identifier: str
    name: str
    host: str
    port: int = DEFAULT_PORT

    def __post_init__(self) -> None:
        if not isinstance(self.identifier, str) or not self.identifier.strip():
            raise ValueError("Device identifier must not be empty")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Device name must not be empty")
        if not isinstance(self.host, str) or not self.host.strip():
            raise ValueError("Device host must not be empty")
        if isinstance(self.port, bool) or not isinstance(self.port, int) or not 1 <= self.port <= 65535:
            raise ValueError("Tesseract port must be an integer between 1 and 65535")
