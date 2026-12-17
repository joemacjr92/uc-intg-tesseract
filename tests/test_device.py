"""Tests for device-level numeric validation helpers and polling configuration."""

import unittest

from intg_tesseract.device import (
    EVENT_POLL_INTERVAL,
    INFO_REFRESH_INTERVAL,
    STATUS_REFRESH_INTERVAL,
    _is_finite_number,
    _is_step_multiple,
)


class DeviceValidationTests(unittest.IsolatedAsyncioTestCase):
    def test_polling_intervals_are_positive(self):
        self.assertGreater(EVENT_POLL_INTERVAL, 0)
        self.assertGreater(INFO_REFRESH_INTERVAL, 0)
        self.assertGreater(STATUS_REFRESH_INTERVAL, 0)

    def test_finite_number_validation_excludes_booleans_and_non_finite_values(self):
        for value in (0, 1, -1.5, 1e100):
            with self.subTest(value=value):
                self.assertTrue(_is_finite_number(value))
        for value in (True, False, "1", None, float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                self.assertFalse(_is_finite_number(value))

    def test_step_multiple_validation(self):
        self.assertTrue(_is_step_multiple(1.5, 0.0, 0.5))
        self.assertTrue(_is_step_multiple(-4.0, -5.0, 1.0))
        self.assertFalse(_is_step_multiple(1.3, 0.0, 0.5))
        self.assertFalse(_is_step_multiple(float("inf"), 0.0, 0.5))

    async def test_set_aspect_ratio_posts_only_supported_parameter(self):
        from types import SimpleNamespace
        from unittest.mock import AsyncMock, Mock

        from intg_tesseract.device import TesseractDevice

        fake = SimpleNamespace(
            is_connected=True,
            name="Test Tesseract",
            _client=SimpleNamespace(request=AsyncMock(return_value={"ok": True})),
            _aspect_ratio=1.78,
            _next_status_refresh=0.0,
            push_update=Mock(),
        )

        self.assertTrue(await TesseractDevice.set_aspect_ratio(fake, 2.39))
        fake._client.request.assert_awaited_once_with(
            "POST", "params", data={"aspect_force": 2.39}
        )
        self.assertEqual(fake._aspect_ratio, 2.39)
        fake.push_update.assert_called_once()

    async def test_set_aspect_ratio_accepts_auto_zero(self):
        from types import SimpleNamespace
        from unittest.mock import AsyncMock, Mock

        from intg_tesseract.device import TesseractDevice

        fake = SimpleNamespace(
            is_connected=True,
            name="Test Tesseract",
            _client=SimpleNamespace(request=AsyncMock(return_value={"ok": True})),
            _aspect_ratio=2.39,
            _next_status_refresh=0.0,
            push_update=Mock(),
        )

        self.assertTrue(await TesseractDevice.set_aspect_ratio(fake, 0.0))
        fake._client.request.assert_awaited_once_with(
            "POST", "params", data={"aspect_force": 0}
        )
        self.assertEqual(fake._aspect_ratio, 0)
        self.assertIs(type(fake._aspect_ratio), int)
        fake.push_update.assert_called_once()

    async def test_set_aspect_ratio_rejects_invalid_values_without_request(self):
        from types import SimpleNamespace
        from unittest.mock import AsyncMock, Mock

        from intg_tesseract.device import TesseractDevice

        fake = SimpleNamespace(
            is_connected=True,
            name="Test Tesseract",
            _client=SimpleNamespace(request=AsyncMock()),
            _aspect_ratio=1.85,
            _next_status_refresh=0.0,
            push_update=Mock(),
        )

        for value in (
            True,
            False,
            "2.39",
            2.1,
            2.3900001,
            float("nan"),
            float("inf"),
            -float("inf"),
        ):
            with self.subTest(value=value):
                self.assertFalse(await TesseractDevice.set_aspect_ratio(fake, value))
        fake._client.request.assert_not_awaited()
        self.assertEqual(fake._aspect_ratio, 1.85)
        fake.push_update.assert_not_called()

    async def test_set_aspect_ratio_failure_preserves_current_state(self):
        from types import SimpleNamespace
        from unittest.mock import AsyncMock, Mock

        from intg_tesseract.device import TesseractDevice

        for response in ({"ok": False, "error": "rejected"}, RuntimeError("transport")):
            if isinstance(response, Exception):
                request = AsyncMock(side_effect=response)
            else:
                request = AsyncMock(return_value=response)
            fake = SimpleNamespace(
                is_connected=True,
                name="Test Tesseract",
                _client=SimpleNamespace(request=request),
                _aspect_ratio=2.0,
                _next_status_refresh=0.0,
                push_update=Mock(),
            )
            self.assertFalse(await TesseractDevice.set_aspect_ratio(fake, 2.39))
            self.assertEqual(fake._aspect_ratio, 2.0)
            fake.push_update.assert_not_called()

    async def test_status_loader_reads_number_and_aspect_state_from_one_response(self):
        from types import SimpleNamespace
        from unittest.mock import AsyncMock, patch

        from intg_tesseract.device import TesseractDevice

        response = {"params": {"aspect_force": 2.2}, "limits": {}}
        fake = SimpleNamespace(
            _client=SimpleNamespace(request=AsyncMock(return_value=response))
        )
        parsed_controls = {"brightness": object()}
        with patch("intg_tesseract.device.parse_number_controls", return_value=parsed_controls):
            controls, aspect_ratio = await TesseractDevice._load_status_controls(fake)

        fake._client.request.assert_awaited_once_with("GET", "status")
        self.assertIs(controls, parsed_controls)
        self.assertEqual(aspect_ratio, 2.2)

    async def test_status_refresh_updates_aspect_ratio_with_number_controls(self):
        from types import SimpleNamespace
        from unittest.mock import AsyncMock, Mock

        from intg_tesseract.device import TesseractDevice

        controls = {"brightness": object()}
        fake = SimpleNamespace(
            name="Test Tesseract",
            _load_status_controls=AsyncMock(return_value=(controls, 2.39)),
            _number_controls={},
            _aspect_ratio=None,
            _next_status_refresh=0.0,
            push_update=Mock(),
        )

        self.assertTrue(await TesseractDevice._refresh_number_controls(fake))
        self.assertIs(fake._number_controls, controls)
        self.assertEqual(fake._aspect_ratio, 2.39)
        fake.push_update.assert_called_once()

    async def test_adjustment_direction_remains_main_branch_behavior(self):
        from types import SimpleNamespace
        from unittest.mock import AsyncMock, Mock

        from intg_tesseract.device import TesseractDevice
        from intg_tesseract.number_parser import NumberControlState

        current = NumberControlState(value=10.0, minimum=0.0, maximum=50.0)
        fake = SimpleNamespace(
            is_connected=True,
            name="Test Tesseract",
            _load_status_controls=AsyncMock(return_value=({"shadow_depth": current}, 2.39)),
            _number_controls={},
            _aspect_ratio=None,
            _next_status_refresh=0.0,
            push_update=Mock(),
            set_number_value=AsyncMock(return_value=True),
        )

        self.assertTrue(await TesseractDevice.adjust_number_value(fake, "shadow_depth", 1))
        self.assertEqual(fake._aspect_ratio, 2.39)
        fake.set_number_value.assert_awaited_once_with("shadow_depth", 9.0)


if __name__ == "__main__":
    unittest.main()
