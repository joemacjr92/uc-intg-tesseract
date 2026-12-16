"""Tests for native OSD toggle and fixed navigation device operations."""

import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from intg_tesseract.device import TesseractDevice


def make_device(request):
    return SimpleNamespace(
        is_connected=True,
        name="Test Tesseract",
        _client=SimpleNamespace(request=request),
        _osd_toggle_lock=asyncio.Lock(),
    )


class NativeControlDeviceTests(unittest.IsolatedAsyncioTestCase):
    async def test_osd_off_reads_fresh_status_then_shows(self):
        request = AsyncMock(side_effect=[{"osd": 0}, {"ok": True}])
        device = make_device(request)

        self.assertTrue(await TesseractDevice.toggle_osd(device))

        self.assertEqual(
            request.await_args_list,
            [
                unittest.mock.call("GET", "status", params={"lite": 1}),
                unittest.mock.call("POST", "osd", params={"show": 1}),
            ],
        )

    async def test_osd_on_reads_fresh_status_then_hides(self):
        request = AsyncMock(side_effect=[{"osd": 1}, {"ok": True}])
        device = make_device(request)

        self.assertTrue(await TesseractDevice.toggle_osd(device))

        self.assertEqual(
            request.await_args_list,
            [
                unittest.mock.call("GET", "status", params={"lite": 1}),
                unittest.mock.call("POST", "osd", params={"show": 0}),
            ],
        )

    async def test_invalid_or_missing_osd_state_never_writes(self):
        invalid_responses = (
            {},
            None,
            {"osd": None},
            {"osd": True},
            {"osd": False},
            {"osd": "0"},
            {"osd": "1"},
            {"osd": -1},
            {"osd": 2},
            {"osd": 0.5},
        )
        for response in invalid_responses:
            with self.subTest(response=response):
                request = AsyncMock(return_value=response)
                device = make_device(request)

                self.assertFalse(await TesseractDevice.toggle_osd(device))
                request.assert_awaited_once_with("GET", "status", params={"lite": 1})

    async def test_status_read_failure_never_writes(self):
        request = AsyncMock(side_effect=RuntimeError("offline"))
        device = make_device(request)

        self.assertFalse(await TesseractDevice.toggle_osd(device))
        request.assert_awaited_once_with("GET", "status", params={"lite": 1})

    async def test_osd_write_failure_or_rejection_returns_false(self):
        for write_result in (RuntimeError("offline"), {"ok": False, "error": "rejected"}, {}):
            with self.subTest(write_result=write_result):
                request = AsyncMock(side_effect=[{"osd": 0}, write_result])
                device = make_device(request)

                self.assertFalse(await TesseractDevice.toggle_osd(device))
                self.assertEqual(request.await_count, 2)

    async def test_disconnected_osd_toggle_does_not_request(self):
        request = AsyncMock()
        device = make_device(request)
        device.is_connected = False

        self.assertFalse(await TesseractDevice.toggle_osd(device))
        request.assert_not_awaited()

    async def test_navigation_uses_only_the_six_fixed_android_key_codes(self):
        expected = {
            "up": 19,
            "down": 20,
            "left": 21,
            "right": 22,
            "select": 23,
            "back": 4,
        }
        for direction, key_code in expected.items():
            with self.subTest(direction=direction):
                request = AsyncMock(return_value={"ok": True})
                device = make_device(request)

                self.assertTrue(await TesseractDevice.send_navigation_key(device, direction))
                request.assert_awaited_once_with("POST", "key", params={"code": key_code})

    async def test_navigation_rejects_unknown_or_disconnected_action(self):
        request = AsyncMock(return_value={"ok": True})
        device = make_device(request)

        self.assertFalse(await TesseractDevice.send_navigation_key(device, "menu"))
        self.assertFalse(await TesseractDevice.send_navigation_key(device, "19"))
        request.assert_not_awaited()

        device.is_connected = False
        self.assertFalse(await TesseractDevice.send_navigation_key(device, "up"))
        request.assert_not_awaited()

    async def test_navigation_api_failure_or_rejection_returns_false(self):
        for result in (RuntimeError("offline"), {"ok": False}, {}):
            with self.subTest(result=result):
                request = AsyncMock(side_effect=result)
                device = make_device(request)

                self.assertFalse(await TesseractDevice.send_navigation_key(device, "up"))

    async def test_concurrent_osd_presses_serialize_read_decide_write(self):
        state = 0
        calls = []

        async def request(method, path, params=None):
            nonlocal state
            calls.append((method, path, params))
            if method == "GET":
                await asyncio.sleep(0)
                return {"osd": state}
            state = params["show"]
            return {"ok": True}

        device = make_device(request)
        results = await asyncio.gather(
            TesseractDevice.toggle_osd(device),
            TesseractDevice.toggle_osd(device),
        )

        self.assertEqual(results, [True, True])
        self.assertEqual(
            calls,
            [
                ("GET", "status", {"lite": 1}),
                ("POST", "osd", {"show": 1}),
                ("GET", "status", {"lite": 1}),
                ("POST", "osd", {"show": 0}),
            ],
        )
        self.assertEqual(state, 0)


if __name__ == "__main__":
    unittest.main()
