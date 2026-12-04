"""Read-only playback and input/output signal sensors for Tesseract VP."""

import logging
from typing import TYPE_CHECKING, Literal

from ucapi.sensor import Attributes, DeviceClasses, Options, States
from ucapi_framework import SensorEntity

if TYPE_CHECKING:
    from intg_tesseract.config import TesseractConfig
    from intg_tesseract.device import TesseractDevice

_LOG = logging.getLogger(__name__)


class TesseractSensor(SensorEntity):
    """Generic sensor backed by one field in the device's event state."""

    def __init__(
        self,
        entity_id: str,
        name: str,
        device: "TesseractDevice",
        state_key: str,
        unit: str | None = None,
    ) -> None:
        options = {Options.CUSTOM_UNIT: unit} if unit else None
        super().__init__(
            entity_id,
            name,
            [],
            {
                Attributes.STATE: States.UNKNOWN,
                Attributes.VALUE: "",
            },
            device_class=DeviceClasses.CUSTOM,
            options=options,
        )
        self._device = device
        self._state_key = state_key
        self.subscribe_to_device(device)

    async def sync_state(self) -> None:
        """Publish the latest value, or an appropriate unavailable/unknown state."""
        if not self._device.is_connected:
            self.update(
                {
                    Attributes.STATE: States.UNAVAILABLE,
                    Attributes.VALUE: "",
                }
            )
            return

        state = self._device.state
        value = getattr(state, self._state_key, None) if state is not None else None
        if value is None:
            self.update(
                {
                    Attributes.STATE: States.UNKNOWN,
                    Attributes.VALUE: "",
                }
            )
            return

        self.update(
            {
                Attributes.STATE: States.ON,
                Attributes.VALUE: value,
            }
        )


class TesseractSignalSensor(SensorEntity):
    """Generic sensor backed by the independent /api/info signal snapshot."""

    def __init__(
        self,
        entity_id: str,
        name: str,
        device: "TesseractDevice",
        section: Literal["input", "output"],
        state_key: str,
        unit: str | None = None,
    ) -> None:
        options = {Options.CUSTOM_UNIT: unit} if unit else None
        super().__init__(
            entity_id,
            name,
            [],
            {
                Attributes.STATE: States.UNKNOWN,
                Attributes.VALUE: "",
            },
            device_class=DeviceClasses.CUSTOM,
            options=options,
        )
        self._device = device
        self._section = section
        self._state_key = state_key
        self.subscribe_to_device(device)

    async def sync_state(self) -> None:
        """Publish signal metadata while keeping it independent of event state."""
        if not self._device.is_connected:
            self.update({Attributes.STATE: States.UNAVAILABLE, Attributes.VALUE: ""})
            return

        signal_state = self._device.signal_state
        section = getattr(signal_state, self._section, None) if signal_state else None
        if section is None:
            value = None
        elif self._state_key == "resolution":
            width = section.width
            height = section.height
            value = f"{width}x{height}" if width is not None and height is not None else None
        else:
            value = getattr(section, self._state_key, None)

        if value is None:
            self.update({Attributes.STATE: States.UNKNOWN, Attributes.VALUE: ""})
            return

        self.update({Attributes.STATE: States.ON, Attributes.VALUE: value})


def create_sensors(config: "TesseractConfig", device: "TesseractDevice") -> list[SensorEntity]:
    """Create the playback and input/output signal sensor set."""
    device_id = config.identifier
    name = config.name
    playback_definitions = (
        ("source", "Source", None),
        ("playing", "Playing", None),
        ("hdr", "HDR Format", None),
        ("output", "Output Mode", None),
        ("aspect", "Aspect Ratio", None),
        ("res", "Source Resolution", None),
        ("fps", "Frame Rate", "fps"),
        ("dtm", "Dynamic Tone Mapping", None),
        ("allm", "ALLM", None),
        ("paused", "Paused", None),
        ("watching", "Watching", None),
    )
    sensors: list[SensorEntity] = [
        TesseractSensor(
            f"sensor.{device_id}.{key}",
            f"{name} {label}",
            device,
            key,
            unit,
        )
        for key, label, unit in playback_definitions
    ]

    signal_definitions = (
        ("input_resolution", "Input Resolution", "input", "resolution", None),
        ("input_fps", "Input Frame Rate", "input", "fps", "fps"),
        ("input_codec", "Input Codec", "input", "codec", None),
        ("input_hdr", "Input HDR Format", "input", "hdr", None),
        ("input_colour", "Input Colour", "input", "colour", None),
        ("input_gamut", "Input Gamut", "input", "gamut", None),
        ("hdmi_output_mode", "HDMI Output Mode", "output", "mode", None),
        ("output_format", "Output Format", "output", "format", None),
        ("output_signal", "Output Signal", "output", "signal", None),
        ("output_colour", "Output Colour", "output", "colour", None),
        ("output_gamut", "Output Gamut", "output", "gamut", None),
    )
    sensors.extend(
        TesseractSignalSensor(
            f"sensor.{device_id}.{key}",
            f"{name} {label}",
            device,
            section,
            state_key,
            unit,
        )
        for key, label, section, state_key, unit in signal_definitions
    )

    _LOG.info("Created %d Tesseract sensors for %s", len(sensors), name)
    return sensors
