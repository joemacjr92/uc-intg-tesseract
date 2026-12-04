"""Tesseract device lifecycle and conservative event/signal polling."""

import logging
import time

from ucapi_framework import DeviceEvents, PollingDevice

from intg_tesseract.api_client import TesseractApiClient
from intg_tesseract.config import TesseractConfig
from intg_tesseract.events import parse_event_batch
from intg_tesseract.exceptions import TesseractResponseError
from intg_tesseract.preset_parser import parse_presets
from intg_tesseract.signal_parser import parse_info
from intg_tesseract.signal_state import TesseractSignalState

_LOG = logging.getLogger(__name__)

EVENT_POLL_INTERVAL = 2
INFO_REFRESH_INTERVAL = 30


class TesseractDevice(PollingDevice):
    """Own the shared HTTP client and publish playback and signal snapshots."""

    def __init__(self, device_config: TesseractConfig, **kwargs):
        super().__init__(device_config, poll_interval=EVENT_POLL_INTERVAL, **kwargs)
        self._client = TesseractApiClient(device_config.host, device_config.port)
        self._event_cursor: int | None = None
        self._signal_state: TesseractSignalState | None = None
        self._presets: list[str] = []
        self._selected_preset = ""
        self._next_info_refresh = 0.0
        # PollingDevice emits CONNECTED only after its polling task is active.
        # Coordinator entities are skipped by the framework's connected handler,
        # so publish the initial snapshot from this event, not establish_connection().
        self.events.on(DeviceEvents.CONNECTED, self._on_connected)

    def _on_connected(self, device_id: str) -> None:
        """Notify subscribed entities after the framework marks polling active."""
        if device_id == self.identifier:
            self.push_update()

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

    @property
    def presets(self) -> list[str]:
        """Return the saved profile names available to the Remote."""
        return list(self._presets)

    @property
    def selected_preset(self) -> str:
        """Return the profile most recently loaded through this integration."""
        return self._selected_preset

    @property
    def signal_state(self) -> TesseractSignalState | None:
        """Return the most recently loaded /api/info signal snapshot."""
        return self._signal_state

    async def _load_signal_info(self) -> TesseractSignalState:
        """Fetch and validate a complete /api/info snapshot."""
        response = await self._client.request("GET", "info")
        try:
            return parse_info(response)
        except ValueError as err:
            raise TesseractResponseError(f"Invalid Tesseract /api/info response: {err}") from err

    async def verify_connection(self) -> None:
        """Verify connectivity and retain the initial input/output signal snapshot."""
        self._signal_state = await self._load_signal_info()
        self._next_info_refresh = time.monotonic() + INFO_REFRESH_INTERVAL

    async def establish_connection(self) -> None:
        """Load initial signal and playback snapshots and establish the event cursor."""
        await self.verify_connection()
        response = await self._client.request("GET", "events", params={"since": 0})
        batch = parse_event_batch(response)
        self._state = batch.state
        self._event_cursor = batch.last
        await self._refresh_presets()
        _LOG.info(
            "[%s] Initial playback state loaded (event cursor %d)",
            self.name,
            self._event_cursor,
        )

    async def _refresh_presets(self) -> None:
        """Refresh saved profile names; preset-list failures do not break monitoring."""
        try:
            response = await self._client.request("GET", "presets")
            self._presets = parse_presets(response)
            if self._selected_preset not in self._presets:
                self._selected_preset = ""
        except Exception:
            self._presets = []
            self._selected_preset = ""
            _LOG.warning("[%s] Unable to load saved profiles from /api/presets", self.name, exc_info=True)

    async def load_preset(self, name: str) -> bool:
        """Load one saved profile after an explicit Remote selection."""
        if not self.is_connected or not isinstance(name, str) or name not in self._presets:
            return False
        try:
            response = await self._client.request(
                "POST",
                "presets",
                params={"action": "load", "name": name},
            )
        except Exception:
            _LOG.error("[%s] Unable to load profile %s", self.name, name, exc_info=True)
            return False

        self._selected_preset = name
        self.push_update()
        _LOG.info("[%s] Profile load request completed for %s; API response: %r", self.name, name, response)
        return True

    async def _refresh_signal_info_if_due(self) -> None:
        """Refresh signal metadata without coupling its failures to playback health."""
        now = time.monotonic()
        if now < self._next_info_refresh:
            return

        # Schedule the next attempt even when the processor is temporarily unavailable.
        self._next_info_refresh = now + INFO_REFRESH_INTERVAL
        try:
            signal_state = await self._load_signal_info()
        except Exception:
            _LOG.warning("[%s] Unable to refresh /api/info; retaining last signal snapshot", self.name, exc_info=True)
            return

        if signal_state != self._signal_state:
            self._signal_state = signal_state
            self.push_update()

    async def poll_device(self) -> None:
        """Fetch incremental events and refresh /api/info on a slower independent cadence."""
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

        await self._refresh_signal_info_if_due()

    async def disconnect(self) -> None:
        """Stop polling and close the shared HTTP client."""
        try:
            await super().disconnect()
        finally:
            self._state = None
            self._signal_state = None
            self._presets = []
            self._selected_preset = ""
            self._event_cursor = None
            self._next_info_refresh = 0.0
            await self._client.close()
            self.push_update()
        _LOG.info("[%s] Tesseract API connection closed", self.name)
