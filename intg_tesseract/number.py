"""Unfolded Circle Number entities for Tesseract tone-mapping controls."""

import logging
import math
from typing import TYPE_CHECKING, Any

from ucapi import StatusCodes
from ucapi.number import Attributes, Commands, DisplayMode, Features, Options, States
from ucapi_framework import NumberEntity

from intg_tesseract.number_specs import NUMBER_CONTROL_SPECS

if TYPE_CHECKING:
    from intg_tesseract.config import TesseractConfig
    from intg_tesseract.device import TesseractDevice

_LOG = logging.getLogger(__name__)


def _is_finite_number(value: Any) -> bool:
    """Validate numeric commands without accepting booleans or infinities."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _is_step_multiple(value: float, minimum: float, step: float) -> bool:
    """Check that a value lies on the configured number-entity step grid."""
    position = (value - minimum) / step
    return math.isfinite(position) and math.isclose(
        position,
        round(position),
        rel_tol=0,
        abs_tol=1e-7,
    )


class TesseractNumber(NumberEntity):
    """A slider-backed number entity for one Tesseract picture adjustment."""

    def __init__(
        self,
        entity_id: str,
        name: str,
        device: "TesseractDevice",
        control: str,
    ) -> None:
        spec = NUMBER_CONTROL_SPECS[control]
        self._device = device
        self._control = control
        self._minimum = spec["minimum"]
        self._maximum = spec["maximum"]
        self._step = spec["step"]
        self._decimals = spec["decimals"]

        super().__init__(
            identifier=entity_id,
            name=name,
            features=[Features.VALUE],
            attributes={
                Attributes.STATE: States.UNKNOWN,
                Attributes.VALUE: None,
            },
            options={
                Options.MIN: self._minimum,
                Options.MAX: self._maximum,
                Options.STEP: self._step,
                Options.DECIMALS: self._decimals,
                Options.READABLE: True,
                Options.DISPLAY_MODE: DisplayMode.SLIDER,
            },
            cmd_handler=self._handle_command,
        )
        self.subscribe_to_device(device)

    async def sync_state(self) -> None:
        """Publish the latest value without issuing an API request."""
        if not self._device.is_connected:
            self.set_attributes(state=States.UNAVAILABLE, value=None, update=True)
            return

        control = self._device.number_control(self._control)
        if control is None:
            self.set_attributes(state=States.UNKNOWN, value=None, update=True)
            return

        self.set_attributes(state=States.ON, value=control.value, update=True)

    async def _handle_command(
        self,
        _entity: Any,
        cmd_id: str,
        params: dict[str, Any] | None,
        _websocket: Any | None = None,
    ) -> StatusCodes:
        if cmd_id not in (Commands.SET_VALUE, Commands.INCREMENT, Commands.DECREMENT):
            return StatusCodes.NOT_IMPLEMENTED
        if params is not None and not isinstance(params, dict):
            return StatusCodes.BAD_REQUEST
        params = params or {}

        if not self._device.is_connected:
            return StatusCodes.SERVER_ERROR

        if cmd_id == Commands.SET_VALUE:
            value = params.get("value")
            if (
                not _is_finite_number(value)
                or not self._minimum <= value <= self._maximum
                or not _is_step_multiple(value, self._minimum, self._step)
            ):
                return StatusCodes.BAD_REQUEST
            success = await self._device.set_number_value(self._control, round(value, self._decimals))
        else:
            step = params.get("step", self._step)
            if (
                not _is_finite_number(step)
                or step <= 0
                or not _is_step_multiple(step, 0.0, self._step)
            ):
                return StatusCodes.BAD_REQUEST
            direction = 1 if cmd_id == Commands.INCREMENT else -1
            success = await self._device.adjust_number_value(self._control, direction, step)

        return StatusCodes.OK if success else StatusCodes.SERVER_ERROR


def create_numbers(config: "TesseractConfig", device: "TesseractDevice") -> list[TesseractNumber]:
    """Create the six supported Tesseract tone-mapping controls."""
    return [
        TesseractNumber(
            f"number.{config.identifier}.{control}",
            f"{config.name} {spec['label']}",
            device,
            control,
        )
        for control, spec in NUMBER_CONTROL_SPECS.items()
    ]
