"""Tesseract device lifecycle and conservative event/signal polling."""

import asyncio
import logging
import math
import time
from collections.abc import Mapping
from dataclasses import replace

from ucapi_framework import DeviceEvents, PollingDevice

from intg_tesseract.api_client import TesseractApiClient
from intg_tesseract.aspect_ratio import ASPECT_RATIO_VALUES, parse_aspect_force
from intg_tesseract.config import TesseractConfig
from intg_tesseract.dtm_parser import parse_dtm_presets
from intg_tesseract.events import parse_event_batch
from intg_tesseract.exceptions import TesseractResponseError
from intg_tesseract.number_parser import NumberControlState, parse_number_controls
from intg_tesseract.number_specs import NUMBER_CONTROL_SPECS
from intg_tesseract.preset_parser import parse_presets
from intg_tesseract.signal_parser import parse_info
from intg_tesseract.signal_state import TesseractSignalState

_LOG = logging.getLogger(__name__)

EVENT_POLL_INTERVAL = 2
INFO_REFRESH_INTERVAL = 30
STATUS_REFRESH_INTERVAL = 60


def _is_finite_number(value: object) -> bool:
    """Validate numeric values without accepting booleans or infinities."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _is_step_multiple(value: float, minimum: float, step: float) -> bool:
    """Check that a value lies on the configured step grid."""
    position = (value - minimum) / step
    return math.isfinite(position) and math.isclose(
        position,
        round(position),
        rel_tol=0,
        abs_tol=1e-7,
    )


class TesseractDevice(PollingDevice):
    """Own the shared HTTP client and publish playback, signal and control state."""

    def __init__(self, device_config: TesseractConfig, **kwargs):
        super().__init__(device_config, poll_interval=EVENT_POLL_INTERVAL, **kwargs)
        self._client = TesseractApiClient(device_config.host, device_config.port)
        # Protect the complete OSD read/decide/write operation, not just each HTTP request.
        self._osd_toggle_lock = asyncio.Lock()
        self._event_cursor: int | None = None
        self._signal_state: TesseractSignalState | None = None
        self._number_controls: dict[str, NumberControlState] = {}
        self._aspect_ratio: float | None = None
        self._presets: list[str] = []
        self._selected_preset = ""
        self._dtm_preset_names: dict[int, str] = {}
        self._next_info_refresh = 0.0
        self._next_status_refresh = 0.0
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
    def dtm_preset_slots(self) -> list[int]:
        """Return the DTM preset slots discovered during connection setup."""
        return list(self._dtm_preset_names)

    def dtm_preset_name(self, slot: int) -> str:
        """Return the API-provided name, or a stable fallback before discovery."""
        return self._dtm_preset_names.get(slot, f"DTM Preset {slot}")

    @property
    def selected_preset(self) -> str:
        """Return the profile most recently loaded through this integration."""
        return self._selected_preset

    @property
    def signal_state(self) -> TesseractSignalState | None:
        """Return the most recently loaded /api/info signal snapshot."""
        return self._signal_state

    def number_control(self, control: str) -> NumberControlState | None:
        """Return the latest user-facing value and live range for one control."""
        return self._number_controls.get(control)

    @property
    def aspect_ratio(self) -> float | None:
        """Return the latest params.aspect_force value from /api/status."""
        return self._aspect_ratio

    async def _load_signal_info(self) -> TesseractSignalState:
        """Fetch and validate a complete /api/info snapshot."""
        response = await self._client.request("GET", "info")
        try:
            return parse_info(response)
        except ValueError as err:
            raise TesseractResponseError(f"Invalid Tesseract /api/info response: {err}") from err

    async def _load_status_controls(self) -> tuple[dict[str, NumberControlState], float | None]:
        """Fetch tone controls and aspect-ratio state in one /api/status request."""
        response = await self._client.request("GET", "status")
        try:
            return parse_number_controls(response), parse_aspect_force(response)
        except ValueError as err:
            raise TesseractResponseError(f"Invalid Tesseract /api/status response: {err}") from err

    async def _refresh_number_controls(self, *, publish: bool = True) -> bool:
        """Refresh controls without allowing a status failure to break monitoring."""
        self._next_status_refresh = time.monotonic() + STATUS_REFRESH_INTERVAL
        try:
            controls, aspect_ratio = await self._load_status_controls()
        except Exception:
            _LOG.warning(
                "[%s] Unable to refresh tone-mapping controls from /api/status; retaining last values",
                self.name,
                exc_info=True,
            )
            return False

        changed = controls != self._number_controls or aspect_ratio != self._aspect_ratio
        self._number_controls = controls
        self._aspect_ratio = aspect_ratio
        if changed and publish:
            self.push_update()
        return True

    async def _refresh_number_controls_if_due(self) -> None:
        """Refresh the larger status response on a deliberately slow cadence."""
        if time.monotonic() >= self._next_status_refresh:
            await self._refresh_number_controls()

    async def verify_connection(self) -> None:
        """Verify connectivity and retain the initial input/output signal snapshot."""
        self._signal_state = await self._load_signal_info()
        self._next_info_refresh = time.monotonic() + INFO_REFRESH_INTERVAL

    async def establish_connection(self) -> None:
        """Load initial signal, tone controls and playback snapshots."""
        await self.verify_connection()
        response = await self._client.request("GET", "events", params={"since": 0})
        batch = parse_event_batch(response)
        self._state = batch.state
        self._event_cursor = batch.last
        await self._refresh_presets()
        await self._refresh_dtm_presets()
        # Tone-mapping status is supplementary; failure must not prevent sensors
        # and the profile selector from connecting.
        await self._refresh_number_controls(publish=False)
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

    async def _refresh_dtm_presets(self) -> None:
        """Discover DTM slot names; retain the last valid snapshot on failure."""
        try:
            response = await self._client.request("GET", "dtm-presets")
            presets = parse_dtm_presets(response)
        except Exception:
            _LOG.warning(
                "[%s] Unable to discover DTM preset slots from /api/dtm-presets; retaining last valid names",
                self.name,
                exc_info=True,
            )
            return

        if presets != self._dtm_preset_names:
            self._dtm_preset_names = presets
            self.push_update()

    async def load_dtm_preset(self, slot: int) -> bool:
        """Recall one previously discovered DTM preset slot."""
        if (
            not self.is_connected
            or isinstance(slot, bool)
            or not isinstance(slot, int)
            or slot not in self._dtm_preset_names
        ):
            return False

        try:
            response = await self._client.request(
                "GET",
                "preset",
                params={"dtm": slot},
            )
        except Exception:
            _LOG.error("[%s] Unable to load DTM preset slot %d", self.name, slot, exc_info=True)
            return False

        if not isinstance(response, Mapping) or response.get("ok") is not True:
            if isinstance(response, Mapping):
                error = response.get("error", "missing or false ok response")
            else:
                error = "invalid response"
            _LOG.error("[%s] Tesseract rejected DTM preset slot %d: %s", self.name, slot, error)
            return False

        _LOG.info("[%s] DTM preset slot %d recall accepted by Tesseract", self.name, slot)
        return True

    async def toggle_osd(self) -> bool:
        """Toggle OSD using a fresh, serialized visibility read from /api/status."""
        if not self.is_connected:
            return False

        async with self._osd_toggle_lock:
            if not self.is_connected:
                return False

            try:
                status = await self._client.request("GET", "status", params={"lite": 1})
            except Exception:
                _LOG.error("[%s] Unable to read OSD visibility from /api/status", self.name, exc_info=True)
                return False

            if not isinstance(status, Mapping):
                _LOG.error("[%s] Invalid /api/status response while toggling OSD", self.name)
                return False

            visibility = status.get("osd")
            if (
                isinstance(visibility, bool)
                or not isinstance(visibility, (int, float))
                or visibility not in (0, 1)
            ):
                _LOG.error(
                    "[%s] Refusing OSD toggle because /api/status returned unsupported osd value: %r",
                    self.name,
                    visibility,
                )
                return False

            if not self.is_connected:
                return False

            show = 1 if visibility == 0 else 0
            try:
                response = await self._client.request(
                    "POST",
                    "osd",
                    params={"show": show},
                )
            except Exception:
                _LOG.error("[%s] Unable to %s Tesseract OSD", self.name, "show" if show else "hide", exc_info=True)
                return False

            if not isinstance(response, Mapping) or response.get("ok") is not True:
                error = (
                    response.get("error", "missing or false ok response")
                    if isinstance(response, Mapping)
                    else "invalid response"
                )
                _LOG.error(
                    "[%s] Tesseract rejected OSD %s request: %s",
                    self.name,
                    "show" if show else "hide",
                    error,
                )
                return False

            _LOG.info("[%s] Tesseract OSD %s request accepted", self.name, "show" if show else "hide")
            return True

    async def send_navigation_key(self, direction: str) -> bool:
        """Send one of the six fixed navigation keys to the foreground app."""
        key_codes = {
            "up": 19,
            "down": 20,
            "left": 21,
            "right": 22,
            "select": 23,
            "back": 4,
        }
        if not self.is_connected or not isinstance(direction, str) or direction not in key_codes:
            return False

        key_code = key_codes[direction]
        try:
            response = await self._client.request(
                "POST",
                "key",
                params={"code": key_code},
            )
        except Exception:
            _LOG.error("[%s] Unable to send Tesseract navigation key %s", self.name, direction, exc_info=True)
            return False

        if not isinstance(response, Mapping) or response.get("ok") is not True:
            error = (
                response.get("error", "missing or false ok response")
                if isinstance(response, Mapping)
                else "invalid response"
            )
            _LOG.error(
                "[%s] Tesseract rejected navigation key %s: %s",
                self.name,
                direction,
                error,
            )
            return False

        _LOG.debug("[%s] Sent Tesseract navigation key %s (Android code %d)", self.name, direction, key_code)
        return True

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

    async def set_aspect_ratio(self, value: float) -> bool:
        """Set one supported aspect-ratio override through /api/params."""
        if not self.is_connected or not _is_finite_number(value):
            return False
        api_value = 0 if value == 0 else float(value)
        if api_value not in ASPECT_RATIO_VALUES.values():
            return False
        try:
            response = await self._client.request(
                "POST",
                "params",
                data={"aspect_force": api_value},
            )
        except Exception:
            _LOG.error("[%s] Unable to set aspect_force to %s", self.name, api_value, exc_info=True)
            return False

        if isinstance(response, Mapping) and response.get("ok") is False:
            _LOG.error(
                "[%s] Tesseract rejected aspect_force=%s: %s",
                self.name,
                api_value,
                response.get("error", "unknown API error"),
            )
            return False

        self._aspect_ratio = api_value
        self._next_status_refresh = time.monotonic() + STATUS_REFRESH_INTERVAL
        self.push_update()
        _LOG.info("[%s] Set aspect ratio override to %s", self.name, api_value)
        return True

    async def set_number_value(self, control: str, value: float) -> bool:
        """Write one explicitly requested picture adjustment through /api/params."""
        if not self.is_connected or control not in NUMBER_CONTROL_SPECS or not _is_finite_number(value):
            return False

        state = self._number_controls.get(control)
        spec = NUMBER_CONTROL_SPECS[control]
        if state is None or not state.minimum <= value <= state.maximum:
            return False

        # The advertised step controls the Remote's increment/decrement size;
        # it is not a grid origin for absolute values. Tesseract can report
        # legitimate current values (for example Deep Lift 0.70) that do not
        # align to a grid anchored at the minimum. Rejecting off-grid values
        # here prevents both slider writes and relative adjustments from working.
        value = round(float(value), spec["decimals"])
        api_value = value / spec["api_scale"] + spec["api_offset"]
        try:
            response = await self._client.request(
                "POST",
                "params",
                data={spec["api_key"]: api_value},
            )
        except Exception:
            _LOG.error("[%s] Unable to set %s to %s", self.name, control, value, exc_info=True)
            return False

        if isinstance(response, Mapping) and response.get("ok") is False:
            _LOG.error(
                "[%s] Tesseract rejected %s=%s: %s",
                self.name,
                spec["api_key"],
                api_value,
                response.get("error", "unknown API error"),
            )
            return False

        self._number_controls[control] = replace(state, value=value)
        self._next_status_refresh = time.monotonic() + STATUS_REFRESH_INTERVAL
        self.push_update()
        _LOG.info("[%s] Set tone-mapping control %s to %s", self.name, control, value)
        return True

    async def adjust_number_value(self, control: str, direction: int, step: float | None = None) -> bool:
        """Refresh the current value before applying an increment or decrement."""
        if not self.is_connected or control not in NUMBER_CONTROL_SPECS or direction not in (-1, 1):
            return False

        spec = NUMBER_CONTROL_SPECS[control]
        amount = spec["step"] if step is None else step
        if not _is_finite_number(amount) or amount <= 0:
            return False
        if not _is_step_multiple(float(amount), 0.0, spec["step"]):
            return False

        self._next_status_refresh = time.monotonic() + STATUS_REFRESH_INTERVAL
        try:
            controls, aspect_ratio = await self._load_status_controls()
        except Exception:
            _LOG.warning("[%s] Unable to read current values before adjusting %s", self.name, control, exc_info=True)
            return False

        self._number_controls = controls
        self._aspect_ratio = aspect_ratio
        state = controls.get(control)
        if state is None:
            self.push_update()
            return False

        adjustment_direction = spec.get("adjustment_direction", 1)
        target = round(
            min(
                state.maximum,
                max(state.minimum, state.value + direction * adjustment_direction * float(amount)),
            ),
            spec["decimals"],
        )
        if math.isclose(target, state.value, rel_tol=0, abs_tol=1e-8):
            self.push_update()
            return True

        return await self.set_number_value(control, target)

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
        """Fetch incremental events and refresh independent signal/control snapshots."""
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
        await self._refresh_number_controls_if_due()

    async def disconnect(self) -> None:
        """Stop polling and close the shared HTTP client."""
        try:
            await super().disconnect()
        finally:
            self._state = None
            self._signal_state = None
            self._number_controls = {}
            self._aspect_ratio = None
            self._presets = []
            self._selected_preset = ""
            self._event_cursor = None
            self._next_info_refresh = 0.0
            self._next_status_refresh = 0.0
            await self._client.close()
            self.push_update()
        _LOG.info("[%s] Tesseract API connection closed", self.name)
