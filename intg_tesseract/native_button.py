"""Native OSD and fixed navigation Remote buttons for Tesseract VP."""

import logging
from typing import TYPE_CHECKING, Any

from ucapi import StatusCodes, button
from ucapi_framework import ButtonEntity

if TYPE_CHECKING:
    from intg_tesseract.config import TesseractConfig
    from intg_tesseract.device import TesseractDevice

_LOG = logging.getLogger(__name__)

_NATIVE_BUTTONS = (
    ("osd", "OSD", "osd"),
    ("nav_up", "Up", "up"),
    ("nav_down", "Down", "down"),
    ("nav_left", "Left", "left"),
    ("nav_right", "Right", "right"),
    ("nav_select", "Select", "select"),
    ("nav_back", "Back", "back"),
)


class TesseractNativeButton(ButtonEntity):
    """Momentary OSD or fixed navigation action."""

    def __init__(
        self,
        entity_id: str,
        name: str,
        device: "TesseractDevice",
        action: str,
    ) -> None:
        super().__init__(entity_id, name, cmd_handler=self._handle_command)
        self._device = device
        self._action = action
        self.subscribe_to_device(device)

    async def sync_state(self) -> None:
        """Mirror device connection availability."""
        self.set_state(
            button.States.AVAILABLE if self._device.is_connected else button.States.UNAVAILABLE,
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
        if not self._device.is_connected:
            return StatusCodes.SERVER_ERROR

        try:
            if self._action == "osd":
                success = await self._device.toggle_osd()
            else:
                success = await self._device.send_navigation_key(self._action)
        except Exception:
            _LOG.exception(
                "[%s] Failed to execute native Tesseract button action %s",
                self._device.log_id,
                self._action,
            )
            return StatusCodes.SERVER_ERROR

        return StatusCodes.OK if success else StatusCodes.SERVER_ERROR


def create_native_buttons(
    config: "TesseractConfig",
    device: "TesseractDevice",
) -> list[TesseractNativeButton]:
    """Create the seven fixed-ID native OSD and navigation buttons."""
    return [
        TesseractNativeButton(
            f"button.{config.identifier}.{entity_suffix}",
            name,
            device,
            action,
        )
        for entity_suffix, name, action in _NATIVE_BUTTONS
    ]
