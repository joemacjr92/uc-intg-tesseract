"""Tests for saved-profile response validation."""

import unittest

from intg_tesseract.preset_parser import parse_preset_settings, parse_presets


class PresetParserTests(unittest.TestCase):
    def test_parses_named_objects(self):
        self.assertEqual(
            parse_presets({"presets": [{"name": "Profile 1"}, {"name": "Profile 2"}]}),
            ["Profile 1", "Profile 2"],
        )

    def test_parses_name_list(self):
        self.assertEqual(parse_presets({"presets": ["Profile 1", "Profile 2"]}), ["Profile 1", "Profile 2"])

    def test_parses_name_mapping(self):
        self.assertEqual(parse_presets({"presets": {"Profile 1": {}, "Profile 2": {}}}), ["Profile 1", "Profile 2"])

    def test_removes_blank_and_duplicate_names(self):
        self.assertEqual(
            parse_presets({"presets": [{"name": " Profile 1 "}, {"name": "Profile 1"}, {"name": " "}] }),
            ["Profile 1"],
        )

    def test_parses_complete_preset_settings(self):
        response = {
            "presets": [
                {"name": "Profile 1", "params": {"target_nits": 100, "mode": "sdr"}},
                {"name": "Profile 2", "params": {"target_nits": 120}},
            ]
        }
        self.assertEqual(
            parse_preset_settings(response),
            {
                "Profile 1": {"target_nits": 100, "mode": "sdr"},
                "Profile 2": {"target_nits": 120},
            },
        )

    def test_rejects_preset_without_settings(self):
        with self.assertRaises(ValueError):
            parse_preset_settings({"presets": [{"name": "Profile 1"}]})

    def test_rejects_malformed_responses(self):
        for response in (None, [], {}, {"presets": "invalid"}, {"presets": [None]}):
            with self.subTest(response=response), self.assertRaises(ValueError):
                parse_presets(response)


if __name__ == "__main__":
    unittest.main()
