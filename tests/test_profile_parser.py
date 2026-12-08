"""Tests for source-category profile response validation."""

import unittest

from intg_tesseract.profile_parser import PROFILE_CATEGORIES, parse_profiles


class ProfileParserTests(unittest.TestCase):
    def test_parses_all_source_categories(self):
        response = {
            "kind": "sdr",
            "map": {
                "game": "Game",
                "hdmi": "",
                "film": "Cinema",
                "video": "Video",
                "sdr": "Day",
            },
        }
        self.assertEqual(
            parse_profiles(response),
            {"game": "Game", "hdmi": "", "film": "Cinema", "video": "Video", "sdr": "Day"},
        )

    def test_missing_categories_default_to_unassigned(self):
        self.assertEqual(
            parse_profiles({"kind": "sdr", "map": {"sdr": "Day"}}),
            {category: ("Day" if category == "sdr" else "") for category in PROFILE_CATEGORIES},
        )

    def test_rejects_malformed_responses(self):
        for response in (None, [], {}, {"map": []}, {"map": {"game": None}}):
            with self.subTest(response=response), self.assertRaises(ValueError):
                parse_profiles(response)


if __name__ == "__main__":
    unittest.main()
