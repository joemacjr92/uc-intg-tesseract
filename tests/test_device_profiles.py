"""Tests for preset and source-profile API operations."""

import unittest
from unittest.mock import AsyncMock, PropertyMock, patch

from intg_tesseract.config import TesseractConfig
from intg_tesseract.device import TesseractDevice


class DeviceProfileOperationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.device = object.__new__(TesseractDevice)
        self.device._device_config = TesseractConfig("test", "Test Tesseract", "processor.local")
        self.device._client = AsyncMock()
        self.device._presets = ["Profile 1", "Profile 2", "Profile 3"]
        self.device._selected_preset = ""
        self.device._profiles = {
            "game": "", "hdmi": "", "film": "", "video": "", "sdr": ""
        }
        self.device.push_update = lambda: None
        self.connected = patch.object(
            TesseractDevice, "is_connected", new_callable=PropertyMock, return_value=True
        )
        self.connected.start()
        self.addCleanup(self.connected.stop)

    async def test_load_preset_posts_form_data(self):
        self.device._client.request.return_value = {"ok": True}
        result = await self.device.load_preset("Profile 1")
        self.assertTrue(result)
        self.device._client.request.assert_awaited_once_with(
            "POST", "presets", data={"action": "load", "name": "Profile 1"}
        )
        self.assertEqual(self.device._selected_preset, "Profile 1")

    async def test_load_preset_rejects_application_error(self):
        self.device._client.request.return_value = {"ok": False, "error": "bad preset"}
        result = await self.device.load_preset("Profile 1")
        self.assertFalse(result)
        self.assertEqual(self.device._selected_preset, "")

    async def test_load_preset_rejects_unknown_name_without_request(self):
        result = await self.device.load_preset("Unknown")
        self.assertFalse(result)
        self.device._client.request.assert_not_awaited()

    async def test_profile_assignment_posts_form_and_verifies_get(self):
        self.device._client.request.side_effect = [
            {"ok": True},
            {
                "kind": "sdr",
                "map": {
                    "game": "Profile 2", "hdmi": "", "film": "",
                    "video": "", "sdr": "",
                },
            },
        ]
        result = await self.device.set_profile_mapping("game", "Profile 2")
        self.assertTrue(result)
        self.assertEqual(
            self.device._client.request.await_args_list[0].args,
            ("POST", "profiles"),
        )
        self.assertEqual(
            self.device._client.request.await_args_list[0].kwargs,
            {"data": {"kind": "game", "preset": "Profile 2"}},
        )
        self.assertEqual(
            self.device._client.request.await_args_list[1].args,
            ("GET", "profiles"),
        )
        self.assertEqual(self.device._profiles["game"], "Profile 2")

    async def test_profile_assignment_rejects_failed_verification(self):
        self.device._client.request.side_effect = [
            {"ok": True},
            {
                "kind": "sdr",
                "map": {
                    "game": "", "hdmi": "", "film": "",
                    "video": "", "sdr": "",
                },
            },
        ]
        result = await self.device.set_profile_mapping("game", "Profile 2")
        self.assertFalse(result)
        self.assertEqual(self.device._profiles["game"], "")

    async def test_empty_profile_assignment_is_sent_to_clear_mapping(self):
        self.device._client.request.side_effect = [
            {"ok": True},
            {
                "kind": "sdr",
                "map": {
                    "game": "", "hdmi": "", "film": "",
                    "video": "", "sdr": "",
                },
            },
        ]
        result = await self.device.set_profile_mapping("game", "")
        self.assertTrue(result)
        self.assertEqual(
            self.device._client.request.await_args_list[0].kwargs,
            {"data": {"kind": "game", "preset": ""}},
        )


if __name__ == "__main__":
    unittest.main()
