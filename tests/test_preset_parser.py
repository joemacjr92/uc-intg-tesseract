"""Tests for saved-profile response validation."""

import unittest

from intg_tesseract.preset_parser import parse_presets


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

    def test_rejects_malformed_responses(self):
        for response in (None, [], {}, {"presets": "invalid"}, {"presets": [None]}):
            with self.subTest(response=response), self.assertRaises(ValueError):
                parse_presets(response)


if __name__ == "__main__":
    unittest.main()
