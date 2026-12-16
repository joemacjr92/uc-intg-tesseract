"""Tests for DTM preset slot response validation."""

import unittest

from intg_tesseract.dtm_parser import parse_dtm_presets


class DtmPresetParserTests(unittest.TestCase):
    def test_parses_and_sorts_slot_names(self):
        self.assertEqual(
            parse_dtm_presets(
                {
                    "slots": [
                        {"slot": 3, "name": "Custom HDR"},
                        {"slot": 1, "name": "Cinema"},
                        {"slot": 2, "name": "Bright Room"},
                    ]
                }
            ),
            {1: "Cinema", 2: "Bright Room", 3: "Custom HDR"},
        )

    def test_preserves_api_name_exactly(self):
        self.assertEqual(
            parse_dtm_presets({"slots": [{"slot": 1, "name": "  My Preset  "}]}),
            {1: "  My Preset  "},
        )

    def test_accepts_an_empty_slot_list(self):
        self.assertEqual(parse_dtm_presets({"slots": []}), {})

    def test_rejects_malformed_responses(self):
        invalid = (
            None,
            [],
            {},
            {"slots": None},
            {"slots": "invalid"},
            {"slots": [None]},
            {"slots": [{"name": "Cinema"}]},
            {"slots": [{"slot": 1}]},
            {"slots": [{"slot": 1, "name": ""}]},
            {"slots": [{"slot": 1, "name": "   "}]},
            {"slots": [{"slot": 1, "name": None}]},
            {"slots": [{"slot": 1, "name": 123}]},
            {"slots": [{"slot": True, "name": "Cinema"}]},
            {"slots": [{"slot": "1", "name": "Cinema"}]},
            {"slots": [{"slot": 0, "name": "Cinema"}]},
            {"slots": [{"slot": 4, "name": "Cinema"}]},
            {"slots": [{"slot": 1, "name": "One"}, {"slot": 1, "name": "Duplicate"}]},
        )
        for response in invalid:
            with self.subTest(response=response), self.assertRaises(ValueError):
                parse_dtm_presets(response)


if __name__ == "__main__":
    unittest.main()
