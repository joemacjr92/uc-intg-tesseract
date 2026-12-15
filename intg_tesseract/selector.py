"""Select entities for Tesseract VP settings and saved profiles."""

import logging
from typing import TYPE_CHECKING, Any

from ucapi import StatusCodes
from ucapi.select import Attributes, Commands, States
from ucapi_framework import SelectEntity

from intg_tesseract.aspect_ratio import (
    ASPECT_RATIO_OPTIONS,
    ASPECT_RATIO_VALUES,
    aspect_ratio_option,
)

if TYPE_CHECKING:
    from intg_tesseract.config import TesseractConfig
    from intg_tesseract.device import TesseractDevice

_LOG = logging.getLogger(__name__)


class TesseractProfileSelect(SelectEntity):
    """Select a saved profile and explicitly load it on the processor."""

    def __init__(self, entity_id: str, name: str, device: "TesseractDevice") -> None:
        super().__init__(
            entity_id,
            name,
            {
                Attributes.STATE: States.UNKNOWN,
                Attributes.OPTIONS: [],
                Attributes.CURRENT_OPTION: "",
            },
            cmd_handler=self._handle_command,
        )
        self._device = device
        self.subscribe_to_device(device)

    async def sync_state(self) -> None:
        """Publish the available profiles without issuing any device command."""
        if not self._device.is_connected:
            self.update(
                {
                    Attributes.STATE: States.UNAVAILABLE,
                    Attributes.OPTIONS: [],
                    Attributes.CURRENT_OPTION: "",
                }
            )
            return

        self.update(
            {
                Attributes.STATE: States.ON,
                Attributes.OPTIONS: self._device.presets,
                Attributes.CURRENT_OPTION: self._device.selected_preset,
            }
        )

    async def _handle_command(
        self, entity: Any, cmd_id: str, params: dict[str, Any] | None
    ) -> StatusCodes:
        if cmd_id != Commands.SELECT_OPTION:
            return StatusCodes.NOT_IMPLEMENTED

        option = params.get("option") if params else None
        if not isinstance(option, str) or not option:
            return StatusCodes.BAD_REQUEST
        if not self._device.is_connected:
            return StatusCodes.SERVER_ERROR
        if option not in self._device.presets:
            return StatusCodes.BAD_REQUEST

        try:
            loaded = await self._device.load_preset(option)
        except Exception:
            _LOG.exception("[%s] Failed to load profile %s", self._device.log_id, option)
            return StatusCodes.SERVER_ERROR

        return StatusCodes.OK if loaded else StatusCodes.SERVER_ERROR


def create_selects(config: "TesseractConfig", device: "TesseractDevice") -> list[TesseractProfileSelect]:
    """Create the Tesseract Remote select entities."""
    return [
        TesseractProfileSelect(
            f"select.{config.identifier}.load_profile",
            f"{config.name} Load Profile",
            device,
        )
    ]

class TesseractAspectRatioSelect(SelectEntity):
    """Select the processor's fixed aspect-ratio override."""

    def __init__(self, entity_id: str, name: str, device: "TesseractDevice") -> None:
        super().__init__(
            entity_id,
            name,
            {
                Attributes.STATE: States.UNKNOWN,
                Attributes.OPTIONS: ASPECT_RATIO_OPTIONS,
                Attributes.CURRENT_OPTION: "",
            },
            cmd_handler=self._handle_command,
        )
        self._device = device
        self.subscribe_to_device(device)

    async def sync_state(self) -> None:
        """Publish the authoritative aspect-ratio setting without writing it."""
        if not self._device.is_connected:
            self.update(
                {
                    Attributes.STATE: States.UNAVAILABLE,
                    Attributes.OPTIONS: [],
                    Attributes.CURRENT_OPTION: "",
                }
            )
            return

        self.update(
            {
                Attributes.STATE: States.ON,
                Attributes.OPTIONS: ASPECT_RATIO_OPTIONS,
                Attributes.CURRENT_OPTION: aspect_ratio_option(self._device.aspect_ratio),
            }
        )

    async def _handle_command(
        self, entity: Any, cmd_id: str, params: dict[str, Any] | None
    ) -> StatusCodes:
        if cmd_id != Commands.SELECT_OPTION:
            return StatusCodes.NOT_IMPLEMENTED

        option = params.get("option") if params else None
        if not isinstance(option, str) or option not in ASPECT_RATIO_VALUES:
            return StatusCodes.BAD_REQUEST
        if not self._device.is_connected:
            return StatusCodes.SERVER_ERROR

        try:
            success = await self._device.set_aspect_ratio(ASPECT_RATIO_VALUES[option])
        except Exception:
            _LOG.exception("[%s] Failed to set aspect ratio to %s", self._device.log_id, option)
            return StatusCodes.SERVER_ERROR

        return StatusCodes.OK if success else StatusCodes.SERVER_ERROR


def create_aspect_ratio_selects(
    config: "TesseractConfig", device: "TesseractDevice"
) -> list[TesseractAspectRatioSelect]:
    """Create the Tesseract aspect-ratio Select entity."""
    return [
        TesseractAspectRatioSelect(
            f"select.{config.identifier}.aspect_ratio",
            f"{config.name} Aspect Ratio",
            device,
        )
    ]

