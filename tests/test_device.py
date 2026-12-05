"""Tests for device-level numeric validation helpers and polling configuration."""

import unittest

from intg_tesseract.device import (
    EVENT_POLL_INTERVAL,
    INFO_REFRESH_INTERVAL,
    STATUS_REFRESH_INTERVAL,
    _is_finite_number,
    _is_step_multiple,
)


class DeviceValidationTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
