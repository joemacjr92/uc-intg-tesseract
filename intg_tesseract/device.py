"""Tesseract device lifecycle and conservative event polling."""

import logging

from ucapi_framework import PollingDevice

from intg_tesseract.api_client import TesseractApiClient
from intg_tesseract.config import TesseractConfig
from intg_tesseract.events import parse_event_batch
from intg_tesseract.exceptions import TesseractResponseError

_LOG = logging.getLogger(__name__)

EVENT_POLL_INTERVAL = 2


class TesseractDevice(PollingDevice):
    """Own the shared HTTP client and publish the current playback snapshot."""

    def __init__(self, device_config: TesseractConfig, **kwargs):
        super().__init__(device_config, poll_interval=EVENT_POLL_INTERVAL, **kwargs)
        self._client = TesseractApiClient(device_config.host, device_config.port)
        self._event_cursor: int | None = None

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

    async def establish_connection(self) -> None:
        """Load the initial consolidated state and establish the event cursor."""
        await self.verify_connection()
        response = await self._client.request("GET", "events", params={"since": 0})
        batch = parse_event_batch(response)
        self._state = batch.state
        self._event_cursor = batch.last
        _LOG.info(
            "[%s] Initial playback state loaded (event cursor %d)",
            self.name,
            self._event_cursor,
        )

    async def poll_device(self) -> None:
        """Fetch incremental events; the response snapshot also repairs any event gap."""
        if self._event_cursor is None:
            response = await self._client.request("GET", "events", params={"since": 0})
            batch = parse_event_batch(response)
        else:
            try:
                response = await self._client.request(
                    "GET", "events", params={"since": self._event_cursor}
                )
                batch = parse_event_batch(response, self._event_cursor)
            except Exception:
                if self._state is not None:
                    self._state = None
                    self.push_update()
                raise

        if batch.gap_detected:
            _LOG.warning(
                "[%s] Event history gap detected; applying current state snapshot at cursor %d",
                self.name,
                batch.last,
            )

        changed = batch.state != self._state
        self._state = batch.state
        self._event_cursor = batch.last
        if changed:
            self.push_update()

    async def disconnect(self) -> None:
        """Stop polling and close the shared HTTP client."""
        try:
            await super().disconnect()
        finally:
            self._state = None
            self._event_cursor = None
            await self._client.close()
            self.push_update()
        _LOG.info("[%s] Tesseract API connection closed", self.name)
