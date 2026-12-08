"""Tesseract device lifecycle and conservative event/signal polling."""

import asyncio
import logging
import math
import time
from collections.abc import Mapping
from dataclasses import replace

from ucapi_framework import DeviceEvents, PollingDevice

from intg_tesseract.api_client import TesseractApiClient
from intg_tesseract.config import TesseractConfig
from intg_tesseract.events import parse_event_batch
from intg_tesseract.exceptions import TesseractResponseError
from intg_tesseract.number_parser import NumberControlState, parse_number_controls
from intg_tesseract.number_specs import NUMBER_CONTROL_SPECS
from intg_tesseract.preset_parser import parse_preset_settings, parse_presets
from intg_tesseract.profile_parser import PROFILE_CATEGORIES, parse_profiles
from intg_tesseract.signal_parser import parse_info
from intg_tesseract.signal_state import TesseractSignalState

_LOG = logging.getLogger(__name__)

EVENT_POLL_INTERVAL = 2
INFO_REFRESH_INTERVAL = 30
STATUS_REFRESH_INTERVAL = 60
PRESET_VERIFY_ATTEMPTS = 5
PRESET_VERIFY_INTERVAL = 0.5


def _is_finite_number(value: object) -> bool:
    """Validate numeric values without accepting booleans or infinities."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _preset_value_matches(expected: object, actual: object) -> bool:
    """Compare JSON settings, allowing insignificant floating-point representation noise."""
    if isinstance(expected, bool) or isinstance(actual, bool):
        return expected is actual
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        return math.isclose(float(expected), float(actual), rel_tol=1e-7, abs_tol=1e-7)
    if isinstance(expected, Mapping) and isinstance(actual, Mapping):
        return all(key in actual and _preset_value_matches(value, actual[key]) for key, value in expected.items())
    if isinstance(expected, list) and isinstance(actual, list):
        return len(expected) == len(actual) and all(
            _preset_value_matches(left, right) for left, right in zip(expected, actual)
        )
    return expected == actual


def _preset_matches(settings: Mapping[str, object], current: Mapping[str, object]) -> bool:
    """Check every setting stored in a preset against the live /api/status params."""
    return bool(settings) and all(
        key in current and _preset_value_matches(value, current[key])
        for key, value in settings.items()
    )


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
        self._event_cursor: int | None = None
        self._signal_state: TesseractSignalState | None = None
        self._number_controls: dict[str, NumberControlState] = {}
        self._presets: list[str] = []
        self._preset_settings: dict[str, dict[str, object]] = {}
        self._selected_preset = ""
        self._profiles: dict[str, str] = {category: "" for category in PROFILE_CATEGORIES}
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
    def selected_preset(self) -> str:
        """Return the uniquely matching preset inferred from live Tesseract settings."""
        return self._selected_preset

    @property
    def profiles(self) -> dict[str, str]:
        """Return the latest verified source-category-to-preset assignments."""
        return dict(self._profiles)

    @property
    def signal_state(self) -> TesseractSignalState | None:
        """Return the most recently loaded /api/info signal snapshot."""
        return self._signal_state

    def number_control(self, control: str) -> NumberControlState | None:
        """Return the latest user-facing value and live range for one control."""
        return self._number_controls.get(control)

    async def _load_signal_info(self) -> TesseractSignalState:
        """Fetch and validate a complete /api/info snapshot."""
        response = await self._client.request("GET", "info")
        try:
            return parse_info(response)
        except ValueError as err:
            raise TesseractResponseError(f"Invalid Tesseract /api/info response: {err}") from err

    async def _load_status_response(self) -> Mapping[str, object]:
        """Fetch the complete live status document used for controls and preset matching."""
        response = await self._client.request("GET", "status")
        if not isinstance(response, Mapping) or not isinstance(response.get("params"), Mapping):
            raise TesseractResponseError("Invalid Tesseract /api/status response: missing params object")
        return response

    def _sync_selected_preset(self, current_params: Mapping[str, object]) -> bool:
        """Infer the active saved preset only when exactly one preset matches live settings."""
        matches = [
            name for name, settings in self._preset_settings.items()
            if _preset_matches(settings, current_params)
        ]
        selected = matches[0] if len(matches) == 1 else ""
        changed = selected != self._selected_preset
        self._selected_preset = selected
        return changed

    async def _load_number_controls(self) -> dict[str, NumberControlState]:
        """Fetch current tone-mapping values and their API-supported limits."""
        response = await self._load_status_response()
        self._sync_selected_preset(response["params"])
        try:
            return parse_number_controls(response)
        except ValueError as err:
            raise TesseractResponseError(f"Invalid Tesseract /api/status response: {err}") from err

    async def _refresh_number_controls(self, *, publish: bool = True) -> bool:
        """Refresh controls without allowing a status failure to break monitoring."""
        self._next_status_refresh = time.monotonic() + STATUS_REFRESH_INTERVAL
        try:
            response = await self._load_status_response()
            controls = parse_number_controls(response)
            preset_changed = self._sync_selected_preset(response["params"])
        except Exception:
            _LOG.warning(
                "[%s] Unable to refresh tone-mapping controls from /api/status; retaining last values",
                self.name,
                exc_info=True,
            )
            return False

        changed = controls != self._number_controls
        self._number_controls = controls
        if (changed or preset_changed) and publish:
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
        await self._refresh_profiles()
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
            self._preset_settings = parse_preset_settings(response)
            if self._selected_preset not in self._presets:
                self._selected_preset = ""
        except Exception:
            self._presets = []
            self._preset_settings = {}
            self._selected_preset = ""
            _LOG.warning("[%s] Unable to load saved profiles from /api/presets", self.name, exc_info=True)

    async def _refresh_profiles(self) -> bool:
        """Refresh source-category mappings without interrupting monitoring."""
        try:
            response = await self._client.request("GET", "profiles")
            self._profiles = parse_profiles(response)
            return True
        except Exception:
            _LOG.warning("[%s] Unable to load source profiles from /api/profiles", self.name, exc_info=True)
            return False

    async def set_profile_mapping(self, category: str, preset: str) -> bool:
        """Assign a saved preset to one source category and verify the result."""
        if not self.is_connected or category not in PROFILE_CATEGORIES:
            return False
        if not isinstance(preset, str) or (preset and preset not in self._presets):
            return False

        try:
            response = await self._client.request(
                "POST", "profiles", data={"kind": category, "preset": preset}
            )
            if isinstance(response, Mapping) and response.get("ok") is False:
                _LOG.error(
                    "[%s] Tesseract rejected profile mapping %s=%s: %s",
                    self.name, category, preset, response.get("error", "unknown API error"),
                )
                return False
            verified = parse_profiles(await self._client.request("GET", "profiles"))
        except Exception:
            _LOG.error("[%s] Unable to set source profile %s=%s", self.name, category, preset, exc_info=True)
            return False

        if verified.get(category) != preset:
            _LOG.error(
                "[%s] Profile mapping verification failed for %s: requested %r, API reports %r",
                self.name, category, preset, verified.get(category),
            )
            self._profiles = verified
            self.push_update()
            return False

        self._profiles = verified
        self.push_update()
        _LOG.info("[%s] Assigned preset %r to source category %s", self.name, preset, category)
        return True

    async def load_preset(self, name: str) -> bool:
        """Load one saved profile after an explicit Remote selection."""
        if not self.is_connected or not isinstance(name, str) or name not in self._presets:
            return False
        try:
            response = await self._client.request(
                "POST",
                "presets",
                data={"action": "load", "name": name},
            )
            if isinstance(response, Mapping) and response.get("ok") is False:
                _LOG.error(
                    "[%s] Tesseract rejected preset load %s: %s",
                    self.name, name, response.get("error", "unknown API error"),
                )
                return False

            status = await self._load_status_response()
            current_params = status["params"]
            # Tesseract acknowledges the load before all live parameters necessarily
            # appear in /api/status. Allow a short settling window before failing.
            for attempt in range(PRESET_VERIFY_ATTEMPTS):
                if _preset_matches(self._preset_settings.get(name, {}), current_params):
                    break
                if attempt + 1 < PRESET_VERIFY_ATTEMPTS:
                    await asyncio.sleep(PRESET_VERIFY_INTERVAL)
                    status = await self._load_status_response()
                    current_params = status["params"]
        except Exception:
            _LOG.error("[%s] Unable to load or verify preset %s", self.name, name, exc_info=True)
            return False

        if not _preset_matches(self._preset_settings.get(name, {}), current_params):
            self._sync_selected_preset(current_params)
            self.push_update()
            _LOG.error(
                "[%s] Preset %s was accepted by the API but live settings did not match after verification",
                self.name, name,
            )
            return False

        self._sync_selected_preset(current_params)
        # If this preset is the only exact match, its name is now reflected in the
        # selector. Identical saved presets are intentionally left unselected.
        self.push_update()
        _LOG.info("[%s] Preset %s loaded and verified against live /api/status settings", self.name, name)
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
            controls = await self._load_number_controls()
        except Exception:
            _LOG.warning("[%s] Unable to read current values before adjusting %s", self.name, control, exc_info=True)
            return False

        self._number_controls = controls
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
            self._presets = []
            self._preset_settings = {}
            self._selected_preset = ""
            self._profiles = {category: "" for category in PROFILE_CATEGORIES}
            self._event_cursor = None
            self._next_info_refresh = 0.0
            self._next_status_refresh = 0.0
            await self._client.close()
            self.push_update()
        _LOG.info("[%s] Tesseract API connection closed", self.name)
