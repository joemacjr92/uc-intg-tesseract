"""Tests for Tesseract number-entity registration and command validation."""

import unittest
from unittest.mock import patch

from ucapi import StatusCodes
from ucapi.number import Commands
from ucapi_framework import NumberEntity

from intg_tesseract.config import TesseractConfig
from intg_tesseract.number import TesseractNumber, create_numbers
from intg_tesseract.number_specs import NUMBER_CONTROL_SPECS


class FakeDevice:
    is_connected = True

    def __init__(self):
        self.set_calls = []
        self.adjust_calls = []

    def number_control(self, _control):
        return None

    async def set_number_value(self, control, value):
        self.set_calls.append((control, value))
        return True

    async def adjust_number_value(self, control, direction, step):
        self.adjust_calls.append((control, direction, step))
        return True


def make_config():
    return TesseractConfig("test", "Test Tesseract", "processor.local")


class NumberEntityTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.subscription_patch = patch.object(NumberEntity, "subscribe_to_device", lambda *_: None)
        self.subscription_patch.start()
        self.addCleanup(self.subscription_patch.stop)
        self.config = make_config()
        self.device = FakeDevice()
        self.entities = create_numbers(self.config, self.device)

    def test_registers_all_configured_controls(self):
        self.assertEqual(len(self.entities), len(NUMBER_CONTROL_SPECS))
        self.assertTrue(all(isinstance(entity, TesseractNumber) for entity in self.entities))
        self.assertEqual(
            [entity.id for entity in self.entities],
            [f"number.test.{control}" for control in NUMBER_CONTROL_SPECS],
        )

    async def test_set_value_sends_validated_remote_value(self):
        entity = next(item for item in self.entities if item._control == "brightness")
        result = await entity._handle_command(entity, Commands.SET_VALUE, {"value": 2.0})
        self.assertEqual(result, StatusCodes.OK)
        self.assertEqual(self.device.set_calls, [("brightness", 2.0)])

    async def test_rejects_off_step_value_without_writing(self):
        entity = next(item for item in self.entities if item._control == "brightness")
        result = await entity._handle_command(entity, Commands.SET_VALUE, {"value": 2.05})
        self.assertEqual(result, StatusCodes.BAD_REQUEST)
        self.assertEqual(self.device.set_calls, [])

    async def test_increment_uses_control_step(self):
        entity = next(item for item in self.entities if item._control == "depth")
        result = await entity._handle_command(entity, Commands.INCREMENT, {})
        self.assertEqual(result, StatusCodes.OK)
        self.assertEqual(self.device.adjust_calls, [("depth", 1, 0.5)])

    async def test_rejects_disconnected_commands(self):
        self.device.is_connected = False
        entity = self.entities[0]
        result = await entity._handle_command(entity, Commands.SET_VALUE, {"value": 1.0})
        self.assertEqual(result, StatusCodes.SERVER_ERROR)
        self.assertEqual(self.device.set_calls, [])


if __name__ == "__main__":
    unittest.main()
