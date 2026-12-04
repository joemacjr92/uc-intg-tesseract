"""Read-only playback and signal sensors for Tesseract VP."""

import logging
from typing import TYPE_CHECKING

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


def create_sensors(config: "TesseractConfig", device: "TesseractDevice") -> list[TesseractSensor]:
    """Create the initial read-only playback/signal sensor set."""
    device_id = config.identifier
    name = config.name
    definitions = (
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
    sensors = [
        TesseractSensor(
            f"sensor.{device_id}.{key}",
            f"{name} {label}",
            device,
            key,
            unit,
        )
        for key, label, unit in definitions
    ]
    _LOG.info("Created %d Tesseract sensors for %s", len(sensors), name)
    return sensors
