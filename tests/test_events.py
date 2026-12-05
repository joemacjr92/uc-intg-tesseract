"""Tests for event-envelope validation and cursor-gap detection."""

import unittest

from intg_tesseract.events import parse_event_batch


def event_batch(last=3, event_ids=(1, 2, 3)):
    return {
        "last": last,
        "state": {"source": "player", "playing": "yes", "hdr": "HDR10"},
        "events": [{"id": event_id, "type": "playing", "value": "yes"} for event_id in event_ids],
    }


class EventParserTests(unittest.TestCase):
    def test_parses_snapshot_and_cursor(self):
        batch = parse_event_batch(event_batch())
        self.assertEqual(batch.last, 3)
        self.assertEqual(batch.state.hdr, "HDR10")
        self.assertEqual([event["id"] for event in batch.events], [1, 2, 3])
        self.assertFalse(batch.gap_detected)

    def test_detects_missing_events_after_cursor(self):
        batch = parse_event_batch(event_batch(last=8, event_ids=(7, 8)), previous_cursor=5)
        self.assertTrue(batch.gap_detected)
        self.assertEqual(batch.last, 8)

    def test_accepts_contiguous_incremental_events(self):
        batch = parse_event_batch(event_batch(last=5, event_ids=(4, 5)), previous_cursor=3)
        self.assertFalse(batch.gap_detected)

    def test_detects_cursor_reset(self):
        batch = parse_event_batch(event_batch(last=1, event_ids=(1,)), previous_cursor=5)
        self.assertTrue(batch.gap_detected)

    def test_rejects_malformed_envelopes(self):
        malformed = (
            None,
            [],
            {},
            {"last": True, "state": {}, "events": []},
            {"last": 0, "state": {}, "events": {}},
            {"last": 0, "state": {}, "events": [{"id": "1"}]},
            {"last": 0, "state": {}, "events": [{"id": 2}]},
            {"last": 2, "state": {}, "events": [{"id": 2}, {"id": 1}]},
        )
        for payload in malformed:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                parse_event_batch(payload)


if __name__ == "__main__":
    unittest.main()
