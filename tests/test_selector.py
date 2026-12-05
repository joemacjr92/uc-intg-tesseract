"""Tests for profile selector entity registration and state synchronization."""

import unittest
from unittest.mock import patch

from ucapi.select import Attributes, States
from ucapi_framework import SelectEntity

from intg_tesseract.config import TesseractConfig
from intg_tesseract.selector import TesseractProfileSelect, create_selects


class FakeDevice:
    is_connected = True
    presets = ["Profile 1", "Profile 2"]
    selected_preset = ""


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


if __name__ == "__main__":
    unittest.main()
