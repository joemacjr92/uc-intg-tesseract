"""Tests for API client configuration and request validation."""

import unittest

from intg_tesseract.api_client import TesseractApiClient


class ApiClientValidationTests(unittest.TestCase):
    def test_default_and_custom_base_urls(self):
        self.assertEqual(
            TesseractApiClient("192.0.2.10").base_url,
            "http://192.0.2.10:8090/api/",
        )
        self.assertEqual(
            TesseractApiClient(" processor.local ", port=18090).base_url,
            "http://processor.local:18090/api/",
        )

    def test_rejects_invalid_host_port_and_timeout(self):
        invalid = (
            lambda: TesseractApiClient(" "),
            lambda: TesseractApiClient("processor", port=0),
            lambda: TesseractApiClient("processor", port=65536),
            lambda: TesseractApiClient("processor", port=True),
            lambda: TesseractApiClient("processor", timeout=0),
            lambda: TesseractApiClient("processor", timeout=-1),
        )
        for factory in invalid:
            with self.subTest(factory=factory), self.assertRaises(ValueError):
                factory()

    def test_rejects_unsupported_methods_before_network_io(self):
        client = TesseractApiClient("processor")
        for method in ("PUT", "DELETE", "PATCH", ""):
            with self.subTest(method=method), self.assertRaises(ValueError):
                # Invalid methods are rejected before a session is created.
                import asyncio
                asyncio.run(client.request(method, "info"))

    def test_rejects_empty_absolute_and_traversal_paths(self):
        client = TesseractApiClient("processor")
        for path in ("", "/status", "../status", "http://example.com"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                import asyncio
                asyncio.run(client.request("GET", path))


if __name__ == "__main__":
    unittest.main()
