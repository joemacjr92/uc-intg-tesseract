"""Minimal Tesseract device lifecycle."""

import logging

from ucapi_framework import PollingDevice

from intg_tesseract.api_client import TesseractApiClient
from intg_tesseract.config import TesseractConfig
from intg_tesseract.exceptions import TesseractError

_LOG = logging.getLogger(__name__)


class TesseractDevice(PollingDevice):
    """Own the shared API client and basic connection lifecycle.

    Periodic state polling is intentionally inactive until event and state
    response formats have been verified against the real processor.
    """

    def __init__(self, device_config: TesseractConfig, **kwargs):
        super().__init__(device_config, poll_interval=3600, **kwargs)
        self._device_config = device_config
        self._client = TesseractApiClient(device_config.host, device_config.port)

    @property
    def identifier(self) -> str:
        return self._device_config.identifier

    @property
    def name(self) -> str:
        return self._device_config.name

    @property
    def address(self) -> str:
        return self._device_config.host

    async def connect(self) -> bool:
        try:
            response = await self._client.request("GET", "info")
            if not isinstance(response, dict):
                _LOG.warning("[%s] Unexpected /api/info response shape", self.name)
                return False
            _LOG.info("[%s] Tesseract API connection established", self.name)
            return True
        except (TesseractError, ValueError):
            _LOG.exception("[%s] Unable to connect to Tesseract API", self.name)
            return False

    async def poll_device(self) -> None:
        """No periodic API requests until the event/state model is implemented."""

    async def disconnect(self) -> None:
        await self._client.close()
        _LOG.info("[%s] Tesseract API connection closed", self.name)
