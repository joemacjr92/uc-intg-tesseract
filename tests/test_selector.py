"""Tests for preset and source-profile selector entities."""

import unittest
from unittest.mock import patch

from ucapi import StatusCodes
from ucapi.select import Attributes, Commands, States
from ucapi_framework import SelectEntity

from intg_tesseract.config import TesseractConfig
from intg_tesseract.profile_parser import PROFILE_CATEGORIES
from intg_tesseract.selector import (
    TesseractProfileSelect,
    TesseractSourceProfileSelect,
    create_selects,
)


class FakeDevice:
    is_connected = True
    presets = ["Profile 1", "Profile 2", "Profile 3"]
    selected_preset = "Profile 1"
    profiles = {"game": "", "hdmi": "", "film": "Profile 2", "video": "", "sdr": ""}

    def __init__(self):
        self.loaded = []
        self.mappings = []

    async def load_preset(self, name):
        self.loaded.append(name)
        return True

    async def set_profile_mapping(self, category, preset):
        self.mappings.append((category, preset))
        return True


class SelectorTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.subscription_patch = patch.object(SelectEntity, "subscribe_to_device", lambda *_: None)
        self.subscription_patch.start()
        self.addCleanup(self.subscription_patch.stop)
        self.config = TesseractConfig("test", "Test Tesseract", "processor.local")
        self.device = FakeDevice()

    def test_creates_preset_loader_and_five_category_selectors(self):
        entities = create_selects(self.config, self.device)
        self.assertEqual(len(entities), 6)
        self.assertIsInstance(entities[0], TesseractProfileSelect)
        self.assertEqual(entities[0].id, "select.test.load_preset")
        self.assertTrue(all(isinstance(entity, TesseractSourceProfileSelect) for entity in entities[1:]))
        self.assertEqual(
            [entity._category for entity in entities[1:]],
            list(PROFILE_CATEGORIES),
        )

    async def test_preset_selector_syncs_options_without_loading(self):
        entity = create_selects(self.config, self.device)[0]
        updates = []
        entity.update = updates.append
        await entity.sync_state()
        self.assertEqual(updates[-1][Attributes.STATE], States.ON)
        self.assertEqual(
            updates[-1][Attributes.OPTIONS],
            ["Profile 1", "Profile 2", "Profile 3"],
        )
        self.assertEqual(updates[-1][Attributes.CURRENT_OPTION], "Profile 1")
        self.assertEqual(self.device.loaded, [])

    async def test_source_selector_syncs_mapping_and_unassigned_option(self):
        entity = create_selects(self.config, self.device)[3]  # film category
        updates = []
        entity.update = updates.append
        await entity.sync_state()
        self.assertEqual(updates[-1][Attributes.STATE], States.ON)
        self.assertEqual(
            updates[-1][Attributes.OPTIONS],
            ["Profile 1", "Profile 2", "Profile 3", ""],
        )
        self.assertEqual(updates[-1][Attributes.CURRENT_OPTION], "Profile 2")

    async def test_selecting_preset_calls_loader(self):
        entity = create_selects(self.config, self.device)[0]
        result = await entity._handle_command(
            entity, Commands.SELECT_OPTION, {"option": "Profile 3"}
        )
        self.assertEqual(result, StatusCodes.OK)
        self.assertEqual(self.device.loaded, ["Profile 3"])

    async def test_selecting_category_assignment_calls_mapping_writer(self):
        entity = create_selects(self.config, self.device)[1]
        result = await entity._handle_command(
            entity, Commands.SELECT_OPTION, {"option": "Profile 2"}
        )
        self.assertEqual(result, StatusCodes.OK)
        self.assertEqual(self.device.mappings, [("game", "Profile 2")])

    async def test_empty_option_clears_category_mapping(self):
        entity = create_selects(self.config, self.device)[1]
        result = await entity._handle_command(entity, Commands.SELECT_OPTION, {"option": ""})
        self.assertEqual(result, StatusCodes.OK)
        self.assertEqual(self.device.mappings, [("game", "")])

    async def test_rejects_unknown_preset(self):
        entity = create_selects(self.config, self.device)[1]
        result = await entity._handle_command(
            entity, Commands.SELECT_OPTION, {"option": "Unknown"}
        )
        self.assertEqual(result, StatusCodes.BAD_REQUEST)
        self.assertEqual(self.device.mappings, [])

    async def test_reports_unavailable_when_disconnected(self):
        self.device.is_connected = False
        entity = create_selects(self.config, self.device)[0]
        updates = []
        entity.update = updates.append
        await entity.sync_state()
        self.assertEqual(updates[-1][Attributes.STATE], States.UNAVAILABLE)


if __name__ == "__main__":
    unittest.main()
