"""Tests for Tesseract aspect-ratio status parsing and option mapping."""

import math
import unittest

from intg_tesseract.aspect_ratio import (
    ASPECT_RATIO_OPTIONS,
    ASPECT_RATIO_VALUES,
    aspect_ratio_option,
    parse_aspect_force,
)


class AspectRatioParserTests(unittest.TestCase):
    def test_fixed_options_and_api_values(self):
        self.assertEqual(
            ASPECT_RATIO_VALUES,
            {
                "Auto": 0.0,
                "1.78": 1.78,
                "1.85": 1.85,
                "2.00": 2.0,
                "2.20": 2.2,
                "2.39": 2.39,
                "2.76": 2.76,
            },
        )
        self.assertEqual(ASPECT_RATIO_OPTIONS, list(ASPECT_RATIO_VALUES))

    def test_parse_aspect_force_from_status(self):
        self.assertEqual(parse_aspect_force({"params": {"aspect_force": 2.39}}), 2.39)
        self.assertEqual(parse_aspect_force({"params": {"aspect_force": 0}}), 0.0)

    def test_parse_aspect_force_missing_or_invalid_is_unknown(self):
        for response in (
            None,
            [],
            {},
            {"params": None},
            {"params": {}},
            {"params": {"aspect_force": True}},
            {"params": {"aspect_force": False}},
            {"params": {"aspect_force": "2.39"}},
            {"params": {"aspect_force": math.nan}},
            {"params": {"aspect_force": math.inf}},
            {"params": {"aspect_force": -math.inf}},
        ):
            with self.subTest(response=response):
                self.assertIsNone(parse_aspect_force(response))

    def test_option_mapping_matches_supported_values(self):
        self.assertEqual(aspect_ratio_option(0), "Auto")
        self.assertEqual(aspect_ratio_option(1.78), "1.78")
        self.assertEqual(aspect_ratio_option(2.0), "2.00")
        self.assertEqual(aspect_ratio_option(2.2), "2.20")
        self.assertEqual(aspect_ratio_option(2.39), "2.39")
        self.assertEqual(aspect_ratio_option(2.76), "2.76")

    def test_option_mapping_accepts_floating_point_noise_within_tolerance(self):
        self.assertEqual(aspect_ratio_option(2.3900000001), "2.39")
        self.assertEqual(aspect_ratio_option(1.7800009), "1.78")
        self.assertEqual(aspect_ratio_option(2.0000005), "2.00")

    def test_option_mapping_rejects_values_outside_tolerance(self):
        for value in (2.390002, 1.7800011, 2.0000011, 2.1):
            with self.subTest(value=value):
                self.assertEqual(aspect_ratio_option(value), "")

    def test_option_mapping_rejects_invalid_or_unknown_values(self):
        for value in (None, True, False, "2.39", math.nan, math.inf, -math.inf):
            with self.subTest(value=value):
                self.assertEqual(aspect_ratio_option(value), "")


if __name__ == "__main__":
    unittest.main()
