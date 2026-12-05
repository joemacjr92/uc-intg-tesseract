"""Tests for playback-state parsing and preservation of raw API data."""

import unittest

from intg_tesseract.state_parser import parse_event_state, parse_status


class StateParserTests(unittest.TestCase):
    def test_status_parser_preserves_unknown_fields(self):
        payload = {"example": {"future_field": [1, 2, 3]}}
        state = parse_status(payload)
        self.assertEqual(state.raw_status, payload)
        self.assertIsNot(state.raw_status, payload)

    def test_status_parser_rejects_non_objects(self):
        for payload in (None, [], "status", 12, True):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                parse_status(payload)

    def test_event_state_maps_fields_and_preserves_raw_payload(self):
        payload = {
            "source": "org.example.player", "playing": "yes", "hdr": "Dolby Vision",
            "output": "2160p24hz", "aspect": "1.78", "dtm": "off", "res": "2160p",
            "fps": "23.976", "allm": "no", "paused": "yes", "watching": "yes",
            "future_field": "retained",
        }
        state = parse_event_state(payload)
        self.assertEqual(state.source, "org.example.player")
        self.assertEqual(state.hdr, "Dolby Vision")
        self.assertEqual(state.fps, "23.976")
        self.assertEqual(state.paused, "yes")
        self.assertEqual(state.raw_status, payload)
        self.assertIsNot(state.raw_status, payload)

    def test_missing_and_null_values_remain_unknown(self):
        state = parse_event_state({"source": None, "playing": "no"})
        self.assertIsNone(state.source)
        self.assertEqual(state.playing, "no")
        self.assertIsNone(state.hdr)

    def test_rejects_non_scalar_event_fields(self):
        for value in (True, [], {}, object()):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_event_state({"fps": value})


if __name__ == "__main__":
    unittest.main()
