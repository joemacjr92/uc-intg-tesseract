"""Tests for input/output signal metadata parsing."""

import unittest

from intg_tesseract.signal_parser import parse_info


def info_payload():
    return {
        "input": {
            "width": 1280, "height": 720, "fps": "59.963", "codec": "H.264",
            "decoder": "decoder", "hdr": "SDR", "fel": 0, "process": "process",
            "file": "file", "colour": "BT.709", "gamut": "BT.709",
            "future_input_field": {"kept": True},
        },
        "output": {
            "width": 3840, "height": 2160, "hz": "59.940", "vic": 97,
            "tmds_mhz": "593.41", "trim": "0", "mode": "2160p60hz",
            "format": "422,12bit", "signal": "SDR", "pq_sink": 1,
            "hdcp": {"authenticated": 1}, "colour": "BT.2020", "gamut": "BT.709",
            "map": "BT.709 to BT.2020", "label": "BT.2020",
        },
        "future_root_field": "retained",
    }


class SignalParserTests(unittest.TestCase):
    def test_keeps_input_and_output_separate(self):
        state = parse_info(info_payload())
        self.assertEqual((state.input.width, state.input.height), (1280, 720))
        self.assertEqual(state.input.fps, "59.963")
        self.assertEqual((state.output.width, state.output.height), (3840, 2160))
        self.assertEqual(state.output.colour, "BT.2020")

    def test_preserves_scalar_types_and_raw_payload(self):
        payload = info_payload()
        state = parse_info(payload)
        self.assertIsInstance(state.input.width, int)
        self.assertEqual(state.raw_info, payload)
        self.assertIsNot(state.raw_info, payload)
        self.assertEqual(state.raw_info["future_root_field"], "retained")
        self.assertEqual(state.raw_info["input"]["future_input_field"], {"kept": True})

    def test_copies_hdcp_metadata(self):
        payload = info_payload()
        state = parse_info(payload)
        self.assertEqual(state.output.hdcp, {"authenticated": 1})
        self.assertIsNot(state.output.hdcp, payload["output"]["hdcp"])

    def test_missing_and_null_fields_remain_unknown(self):
        payload = info_payload()
        del payload["input"]["codec"]
        payload["output"]["mode"] = None
        state = parse_info(payload)
        self.assertIsNone(state.input.codec)
        self.assertIsNone(state.output.mode)

    def test_rejects_non_object_payloads_and_sections(self):
        for payload in (None, [], "info", 12, True):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                parse_info(payload)
        for section in ("input", "output"):
            payload = info_payload()
            payload[section] = []
            with self.subTest(section=section), self.assertRaises(ValueError):
                parse_info(payload)

    def test_rejects_non_scalar_fields_and_invalid_hdcp(self):
        payload = info_payload()
        payload["input"]["fps"] = []
        with self.assertRaises(ValueError):
            parse_info(payload)
        payload = info_payload()
        payload["output"]["hdcp"] = "invalid"
        with self.assertRaises(ValueError):
            parse_info(payload)


if __name__ == "__main__":
    unittest.main()
