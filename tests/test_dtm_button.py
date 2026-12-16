"""Tests for the three momentary DTM preset Remote buttons."""

import unittest
from unittest.mock import patch

from ucapi import StatusCodes, button
from ucapi_framework import ButtonEntity

from intg_tesseract.config import TesseractConfig
from intg_tesseract.dtm_button import (
    TesseractDtmPresetButton,
    create_dtm_preset_buttons,
)


class FakeDevice:
    is_connected = True
    dtm_preset_slots = [1, 2, 3]
    log_id = "Test Tesseract"

    def __init__(self):
        self.loaded_slots = []

    async def load_dtm_preset(self, slot):
        self.loaded_slots.append(slot)
        return True


class DtmPresetButtonTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.subscription_patch = patch.object(ButtonEntity, "subscribe_to_device", lambda *_: None)
        self.subscription_patch.start()
        self.addCleanup(self.subscription_patch.stop)
        self.config = TesseractConfig("test", "Test Tesseract", "processor.local")
        self.device = FakeDevice()

    def test_creates_exactly_three_momentary_buttons(self):
        entities = create_dtm_preset_buttons(self.config, self.device)
        self.assertEqual(len(entities), 3)
        self.assertTrue(all(isinstance(entity, TesseractDtmPresetButton) for entity in entities))
        self.assertEqual(
            [entity.id for entity in entities],
            [
                "button.test.dtm_preset_1",
                "button.test.dtm_preset_2",
                "button.test.dtm_preset_3",
            ],
        )
        self.assertEqual(
            [entity.name["en"] for entity in entities],
            [
                "Test Tesseract Load DTM Preset 1",
                "Test Tesseract Load DTM Preset 2",
                "Test Tesseract Load DTM Preset 3",
            ],
        )

    async def test_syncs_button_availability_from_discovered_slots(self):
        entity = create_dtm_preset_buttons(self.config, self.device)[1]
        entity.update = lambda *_: None
        await entity.sync_state()
        self.assertEqual(entity.attributes[button.Attributes.STATE], button.States.AVAILABLE)

        self.device.dtm_preset_slots = [1, 3]
        await entity.sync_state()
        self.assertEqual(entity.attributes[button.Attributes.STATE], button.States.UNAVAILABLE)

    async def test_reports_unavailable_when_disconnected(self):
        self.device.is_connected = False
        entity = create_dtm_preset_buttons(self.config, self.device)[0]
        entity.update = lambda *_: None
        await entity.sync_state()
        self.assertEqual(entity.attributes[button.Attributes.STATE], button.States.UNAVAILABLE)

    async def test_push_command_recalls_only_its_slot(self):
        entity = create_dtm_preset_buttons(self.config, self.device)[2]
        result = await entity._handle_command(entity, button.Commands.PUSH, None)
        self.assertEqual(result, StatusCodes.OK)
        self.assertEqual(self.device.loaded_slots, [3])

    async def test_rejects_unknown_command_and_unavailable_button(self):
        entity = create_dtm_preset_buttons(self.config, self.device)[0]
        self.assertEqual(
            await entity._handle_command(entity, "not_push", None),
            StatusCodes.NOT_IMPLEMENTED,
        )
        self.device.dtm_preset_slots = []
        self.assertEqual(
            await entity._handle_command(entity, button.Commands.PUSH, None),
            StatusCodes.SERVER_ERROR,
        )
        self.assertEqual(self.device.loaded_slots, [])


if __name__ == "__main__":
    unittest.main()
