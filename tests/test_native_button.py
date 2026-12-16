"""Tests for the seven native OSD and navigation Remote buttons."""

import unittest
from unittest.mock import Mock, patch

from ucapi import StatusCodes, button
from ucapi_framework import ButtonEntity

from intg_tesseract.config import TesseractConfig
from intg_tesseract.native_button import TesseractNativeButton, create_native_buttons


class FakeDevice:
    is_connected = True
    log_id = "Test Tesseract"

    def __init__(self):
        self.osd_presses = 0
        self.navigation_presses = []
        self.osd_result = True
        self.navigation_result = True

    async def toggle_osd(self):
        self.osd_presses += 1
        return self.osd_result

    async def send_navigation_key(self, direction):
        self.navigation_presses.append(direction)
        return self.navigation_result


class NativeButtonTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.subscription_patch = patch.object(ButtonEntity, "subscribe_to_device", lambda *_: None)
        self.subscription_patch.start()
        self.addCleanup(self.subscription_patch.stop)
        self.config = TesseractConfig("test", "Test Tesseract", "processor.local")
        self.device = FakeDevice()

    def test_creates_exactly_seven_buttons_with_stable_ids_names_and_actions(self):
        entities = create_native_buttons(self.config, self.device)

        self.assertEqual(len(entities), 7)
        self.assertTrue(all(isinstance(entity, TesseractNativeButton) for entity in entities))
        self.assertEqual(
            [entity.id for entity in entities],
            [
                "button.test.osd",
                "button.test.nav_up",
                "button.test.nav_down",
                "button.test.nav_left",
                "button.test.nav_right",
                "button.test.nav_select",
                "button.test.nav_back",
            ],
        )
        self.assertEqual(
            [entity.name["en"] for entity in entities],
            ["OSD", "Up", "Down", "Left", "Right", "Select", "Back"],
        )
        self.assertEqual(
            [entity._action for entity in entities],
            ["osd", "up", "down", "left", "right", "select", "back"],
        )

    async def test_syncs_availability_from_device_connection(self):
        entity = create_native_buttons(self.config, self.device)[0]
        entity.update = lambda *_: None

        await entity.sync_state()
        self.assertEqual(entity.attributes[button.Attributes.STATE], button.States.AVAILABLE)

        self.device.is_connected = False
        await entity.sync_state()
        self.assertEqual(entity.attributes[button.Attributes.STATE], button.States.UNAVAILABLE)

    async def test_osd_push_invokes_one_momentary_toggle(self):
        entity = create_native_buttons(self.config, self.device)[0]

        result = await entity._handle_command(entity, button.Commands.PUSH, None)

        self.assertEqual(result, StatusCodes.OK)
        self.assertEqual(self.device.osd_presses, 1)
        self.assertEqual(self.device.navigation_presses, [])

    async def test_navigation_push_dispatches_only_its_fixed_action(self):
        entities = create_native_buttons(self.config, self.device)

        for entity, action in zip(entities[1:], ("up", "down", "left", "right", "select", "back"), strict=True):
            with self.subTest(action=action):
                result = await entity._handle_command(entity, button.Commands.PUSH, None)
                self.assertEqual(result, StatusCodes.OK)

        self.assertEqual(self.device.navigation_presses, ["up", "down", "left", "right", "select", "back"])

    async def test_reports_device_action_failure_to_remote(self):
        entity = create_native_buttons(self.config, self.device)[0]
        self.device.osd_result = False

        result = await entity._handle_command(entity, button.Commands.PUSH, None)

        self.assertEqual(result, StatusCodes.SERVER_ERROR)
        self.assertEqual(self.device.osd_presses, 1)

    async def test_rejects_unsupported_commands_and_disconnected_device(self):
        entity = create_native_buttons(self.config, self.device)[0]

        self.assertEqual(
            await entity._handle_command(entity, "not_push", None),
            StatusCodes.NOT_IMPLEMENTED,
        )
        self.device.is_connected = False
        self.assertEqual(
            await entity._handle_command(entity, button.Commands.PUSH, None),
            StatusCodes.SERVER_ERROR,
        )
        self.assertEqual(self.device.osd_presses, 0)
        self.assertEqual(self.device.navigation_presses, [])


if __name__ == "__main__":
    unittest.main()
