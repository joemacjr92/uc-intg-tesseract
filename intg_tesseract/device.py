"""Minimal Tesseract device lifecycle using the stateless HTTP pattern."""

import logging

from ucapi_framework import StatelessHTTPDevice

from intg_tesseract.api_client import TesseractApiClient
from intg_tesseract.config import TesseractConfig
from intg_tesseract.exceptions import TesseractResponseError

_LOG = logging.getLogger(__name__)


class TesseractDevice(StatelessHTTPDevice):
    """Own the shared API client and verify reachability through /api/info.

    Tesseract exposes a request/response HTTP API. State polling and event
    handling remain deferred until real device responses have been validated.
    """

    def __init__(self, device_config: TesseractConfig, **kwargs):
        super().__init__(device_config, **kwargs)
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

    @property
    def log_id(self) -> str:
        return self._device_config.name

    async def verify_connection(self) -> None:
        """Verify the documented /api/info endpoint returns a JSON object."""
        response = await self._client.request("GET", "info")
        if not isinstance(response, dict):
            raise TesseractResponseError(
                "Tesseract returned an unexpected response from /api/info"
            )

    async def disconnect(self) -> None:
        """Mark the device disconnected and close its shared HTTP client."""
        try:
            await super().disconnect()
        finally:
            await self._client.close()
        _LOG.info("[%s] Tesseract API connection closed", self.name)
