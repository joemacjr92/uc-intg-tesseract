"""Momentary Remote buttons for Tesseract DTM preset recall."""

import logging
from typing import TYPE_CHECKING, Any

from ucapi import StatusCodes, button
from ucapi_framework import ButtonEntity

if TYPE_CHECKING:
    from intg_tesseract.config import TesseractConfig
    from intg_tesseract.device import TesseractDevice

_LOG = logging.getLogger(__name__)


class TesseractDtmPresetButton(ButtonEntity):
    """Recall one discovered DTM preset slot."""

    def __init__(
        self,
        entity_id: str,
        name: str,
        device: "TesseractDevice",
        slot: int,
    ) -> None:
        super().__init__(entity_id, name, cmd_handler=self._handle_command)
        self._device = device
        self._slot = slot
        self.subscribe_to_device(device)

    async def sync_state(self) -> None:
        """Synchronize the API-provided name and button availability."""
        desired_name = self._device.dtm_preset_name(self._slot)
        current_name = self.name
        if isinstance(current_name, dict) and current_name.get("en") != desired_name:
            current_name["en"] = desired_name
            driver = self._device.driver
            if driver is not None:
                try:
                    if not driver.update_entity(self):
                        _LOG.debug(
                            "[%s] DTM button definition is not registered yet: %s",
                            self._device.log_id,
                            self.id,
                        )
                except Exception:
                    _LOG.warning(
                        "[%s] Unable to update DTM button definition for slot %d",
                        self._device.log_id,
                        self._slot,
                        exc_info=True,
                    )

        available = self._device.is_connected and self._slot in self._device.dtm_preset_slots
        self.set_state(
            button.States.AVAILABLE if available else button.States.UNAVAILABLE,
            update=True,
        )

    async def _handle_command(
        self,
        _entity: Any,
        cmd_id: str,
        _params: dict[str, Any] | None,
        _websocket: Any | None = None,
    ) -> StatusCodes:
        if cmd_id != button.Commands.PUSH:
            return StatusCodes.NOT_IMPLEMENTED
        if not self._device.is_connected or self._slot not in self._device.dtm_preset_slots:
            return StatusCodes.SERVER_ERROR

        try:
            success = await self._device.load_dtm_preset(self._slot)
        except Exception:
            _LOG.exception(
                "[%s] Failed to load DTM preset slot %d",
                self._device.log_id,
                self._slot,
            )
            return StatusCodes.SERVER_ERROR

        return StatusCodes.OK if success else StatusCodes.SERVER_ERROR


def create_dtm_preset_buttons(
    config: "TesseractConfig",
    device: "TesseractDevice",
) -> list[TesseractDtmPresetButton]:
    """Create the three fixed-ID DTM preset recall buttons."""
    return [
        TesseractDtmPresetButton(
            f"button.{config.identifier}.dtm_preset_{slot}",
            device.dtm_preset_name(slot),
            device,
            slot,
        )
        for slot in (1, 2, 3)
    ]
