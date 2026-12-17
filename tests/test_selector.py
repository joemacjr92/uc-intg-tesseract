"""Tests for profile selector entity registration and state synchronization."""

import unittest
from unittest.mock import patch

from ucapi import StatusCodes
from ucapi.select import Attributes, Commands, States
from ucapi_framework import SelectEntity

from intg_tesseract.config import TesseractConfig
from intg_tesseract.selector import (
    TesseractAspectRatioSelect,
    TesseractProfileSelect,
    create_aspect_ratio_selects,
    create_selects,
)


class FakeDevice:
    is_connected = True
    presets = ["Profile 1", "Profile 2"]
    selected_preset = ""

    def __init__(self):
        self.aspect_ratio = 2.39
        self.aspect_ratio_calls = []

    async def set_aspect_ratio(self, value):
        self.aspect_ratio_calls.append(value)
        return True


class SelectorTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.subscription_patch = patch.object(SelectEntity, "subscribe_to_device", lambda *_: None)
        self.subscription_patch.start()
        self.addCleanup(self.subscription_patch.stop)
        self.config = TesseractConfig("test", "Test Tesseract", "processor.local")
        self.device = FakeDevice()

    def test_creates_profile_selector(self):
        entities = create_selects(self.config, self.device)
        self.assertEqual(len(entities), 1)
        self.assertIsInstance(entities[0], TesseractProfileSelect)
        self.assertEqual(entities[0].id, "select.test.load_profile")

    async def test_syncs_options_without_loading_profile(self):
        entity = create_selects(self.config, self.device)[0]
        updates = []
        entity.update = updates.append
        await entity.sync_state()
        self.assertEqual(updates[-1][Attributes.STATE], States.ON)
        self.assertEqual(updates[-1][Attributes.OPTIONS], ["Profile 1", "Profile 2"])
        self.assertEqual(updates[-1][Attributes.CURRENT_OPTION], "")

    async def test_reports_unavailable_when_disconnected(self):
        self.device.is_connected = False
        entity = create_selects(self.config, self.device)[0]
        updates = []
        entity.update = updates.append
        await entity.sync_state()
        self.assertEqual(updates[-1][Attributes.STATE], States.UNAVAILABLE)

    def test_creates_aspect_ratio_selector(self):
        entities = create_aspect_ratio_selects(self.config, self.device)
        self.assertEqual(len(entities), 1)
        self.assertIsInstance(entities[0], TesseractAspectRatioSelect)
        self.assertEqual(entities[0].id, "select.test.aspect_ratio")

    async def test_syncs_aspect_ratio_options_and_authoritative_value(self):
        entity = create_aspect_ratio_selects(self.config, self.device)[0]
        updates = []
        entity.update = updates.append
        await entity.sync_state()
        self.assertEqual(updates[-1][Attributes.STATE], States.ON)
        self.assertEqual(
            updates[-1][Attributes.OPTIONS],
            ["Auto", "1.78", "1.85", "2.00", "2.20", "2.39", "2.76"],
        )
        self.assertEqual(updates[-1][Attributes.CURRENT_OPTION], "2.39")

    async def test_aspect_ratio_select_reports_unavailable_when_disconnected(self):
        self.device.is_connected = False
        entity = create_aspect_ratio_selects(self.config, self.device)[0]
        updates = []
        entity.update = updates.append
        await entity.sync_state()
        self.assertEqual(updates[-1][Attributes.STATE], States.UNAVAILABLE)
        self.assertEqual(updates[-1][Attributes.OPTIONS], [])

    async def test_unknown_aspect_ratio_does_not_guess(self):
        self.device.aspect_ratio = 2.1
        entity = create_aspect_ratio_selects(self.config, self.device)[0]
        updates = []
        entity.update = updates.append
        await entity.sync_state()
        self.assertEqual(updates[-1][Attributes.CURRENT_OPTION], "")

    async def test_aspect_ratio_command_maps_label_to_api_value(self):
        entity = create_aspect_ratio_selects(self.config, self.device)[0]
        result = await entity._handle_command(
            entity, Commands.SELECT_OPTION, {"option": "2.20"}
        )
        self.assertEqual(result, StatusCodes.OK)
        self.assertEqual(self.device.aspect_ratio_calls, [2.2])

    async def test_aspect_ratio_command_maps_auto_to_zero(self):
        entity = create_aspect_ratio_selects(self.config, self.device)[0]
        result = await entity._handle_command(
            entity, Commands.SELECT_OPTION, {"option": "Auto"}
        )
        self.assertEqual(result, StatusCodes.OK)
        self.assertEqual(self.device.aspect_ratio_calls, [0])
        self.assertIs(type(self.device.aspect_ratio_calls[0]), int)

    async def test_aspect_ratio_command_rejects_unknown_option(self):
        entity = create_aspect_ratio_selects(self.config, self.device)[0]
        result = await entity._handle_command(
            entity, Commands.SELECT_OPTION, {"option": "2.10"}
        )
        self.assertEqual(result, StatusCodes.BAD_REQUEST)


if __name__ == "__main__":
    unittest.main()
