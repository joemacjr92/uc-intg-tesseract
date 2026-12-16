"""Tests for DTM preset discovery and recall at the device layer."""

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from intg_tesseract.device import TesseractDevice


class DtmPresetDeviceTests(unittest.IsolatedAsyncioTestCase):
    def make_device(self, response=None, side_effect=None):
        request = AsyncMock(return_value=response, side_effect=side_effect)
        return SimpleNamespace(
            _client=SimpleNamespace(request=request),
            _dtm_preset_names={},
            is_connected=True,
            name="Test Tesseract",
            push_update=Mock(),
        )

    async def test_discovers_slot_names_using_shared_client(self):
        device = self.make_device(
            {
                "slots": [
                    {"slot": 1, "name": "Cinema"},
                    {"slot": 2, "name": "Bright Room"},
                    {"slot": 3, "name": "Custom HDR"},
                ]
            }
        )
        await TesseractDevice._refresh_dtm_presets(device)
        device._client.request.assert_awaited_once_with("GET", "dtm-presets")
        self.assertEqual(
            device._dtm_preset_names,
            {1: "Cinema", 2: "Bright Room", 3: "Custom HDR"},
        )
        device.push_update.assert_called_once()

    async def test_discovery_failure_retains_last_valid_names(self):
        device = self.make_device(side_effect=RuntimeError("offline"))
        device._dtm_preset_names = {1: "Cinema", 2: "Bright Room"}
        await TesseractDevice._refresh_dtm_presets(device)
        self.assertEqual(device._dtm_preset_names, {1: "Cinema", 2: "Bright Room"})
        device.push_update.assert_not_called()

    async def test_unchanged_names_do_not_publish_redundant_update(self):
        names = {1: "Cinema"}
        device = self.make_device({"slots": [{"slot": 1, "name": "Cinema"}]})
        device._dtm_preset_names = names.copy()
        await TesseractDevice._refresh_dtm_presets(device)
        device.push_update.assert_not_called()

    async def test_recalls_each_discovered_slot_with_exact_get_request(self):
        for slot in (1, 2, 3):
            with self.subTest(slot=slot):
                device = self.make_device({"ok": True})
                device._dtm_preset_names = {1: "Cinema", 2: "Room", 3: "Custom"}
                self.assertTrue(await TesseractDevice.load_dtm_preset(device, slot))
                device._client.request.assert_awaited_once_with(
                    "GET", "preset", params={"dtm": slot}
                )

    async def test_rejects_application_level_failure(self):
        device = self.make_device({"ok": False, "error": "empty slot"})
        device._dtm_preset_names = {1: "Cinema", 2: "Room", 3: "Custom"}
        self.assertFalse(await TesseractDevice.load_dtm_preset(device, 2))

    async def test_rejects_missing_or_malformed_success_response(self):
        for response in (None, {}, {"ok": 1}, {"ok": "true"}):
            with self.subTest(response=response):
                device = self.make_device(response)
                device._dtm_preset_names = {1: "Cinema"}
                self.assertFalse(await TesseractDevice.load_dtm_preset(device, 1))

    async def test_transport_failure_returns_false(self):
        device = self.make_device(side_effect=RuntimeError("offline"))
        device._dtm_preset_names = {3: "Custom"}
        self.assertFalse(await TesseractDevice.load_dtm_preset(device, 3))

    async def test_disconnected_or_undiscovered_slot_does_not_request(self):
        for connected, names, slot in (
            (False, {1: "Cinema", 2: "Room", 3: "Custom"}, 1),
            (True, {}, 1),
            (True, {1: "Cinema", 2: "Room"}, 3),
            (True, {1: "Cinema", 2: "Room", 3: "Custom"}, True),
            (True, {1: "Cinema", 2: "Room", 3: "Custom"}, 4),
        ):
            with self.subTest(connected=connected, names=names, slot=slot):
                device = self.make_device({"ok": True})
                device.is_connected = connected
                device._dtm_preset_names = names
                self.assertFalse(await TesseractDevice.load_dtm_preset(device, slot))
                device._client.request.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
