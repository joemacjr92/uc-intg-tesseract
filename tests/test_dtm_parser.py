"""Tests for DTM preset slot response validation."""

import unittest

from intg_tesseract.dtm_parser import parse_dtm_presets


class DtmPresetParserTests(unittest.TestCase):
    def test_parses_and_sorts_available_slots(self):
        self.assertEqual(
            parse_dtm_presets(
                {
                    "slots": [
                        {"slot": 3, "name": "DTM 3"},
                        {"slot": 1, "name": "DTM 1"},
                        {"slot": 2, "name": "DTM 2"},
                    ]
                }
            ),
            [1, 2, 3],
        )

    def test_accepts_an_empty_slot_list(self):
        self.assertEqual(parse_dtm_presets({"slots": []}), [])

    def test_rejects_malformed_responses(self):
        invalid = (
            None,
            [],
            {},
            {"slots": None},
            {"slots": "invalid"},
            {"slots": [None]},
            {"slots": [{"name": "DTM 1"}]},
            {"slots": [{"slot": True}]},
            {"slots": [{"slot": "1"}]},
            {"slots": [{"slot": 0}]},
            {"slots": [{"slot": 4}]},
            {"slots": [{"slot": 1}, {"slot": 1}]},
        )
        for response in invalid:
            with self.subTest(response=response), self.assertRaises(ValueError):
                parse_dtm_presets(response)


if __name__ == "__main__":
    unittest.main()
