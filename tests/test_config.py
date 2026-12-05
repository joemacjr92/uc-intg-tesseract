"""Tests for validated Tesseract connection configuration."""

import unittest

from intg_tesseract.config import DEFAULT_PORT, TesseractConfig


class TesseractConfigTests(unittest.TestCase):
    def test_default_port(self):
        config = TesseractConfig("test", "Tesseract", "processor.local")
        self.assertEqual(config.port, DEFAULT_PORT)
        self.assertEqual(config.port, 8090)

    def test_custom_port(self):
        config = TesseractConfig("test", "Tesseract", "processor.local", 18090)
        self.assertEqual(config.port, 18090)

    def test_rejects_blank_required_fields(self):
        for values in (
            (" ", "Tesseract", "processor.local"),
            ("test", " ", "processor.local"),
            ("test", "Tesseract", " "),
        ):
            with self.subTest(values=values), self.assertRaises(ValueError):
                TesseractConfig(*values)

    def test_rejects_invalid_ports(self):
        for port in (0, -1, 65536, True, "8090"):
            with self.subTest(port=port), self.assertRaises(ValueError):
                TesseractConfig("test", "Tesseract", "processor.local", port)


if __name__ == "__main__":
    unittest.main()
