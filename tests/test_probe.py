"""Tests for the Tesseract setup connection probe."""

import unittest
from unittest.mock import patch

from intg_tesseract import probe
from intg_tesseract.exceptions import TesseractConnectionError


class FakeClient:
    response = {"input": {}, "output": {}}
    error = None
    closed = False
    init_args = None

    def __init__(self, host, port):
        type(self).init_args = (host, port)
        type(self).closed = False

    async def request(self, method, path):
        if type(self).error:
            raise type(self).error
        return type(self).response

    async def close(self):
        type(self).closed = True


class ProbeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        FakeClient.response = {"input": {}, "output": {}}
        FakeClient.error = None
        FakeClient.closed = False

    async def test_accepts_json_object_and_closes_client(self):
        with patch.object(probe, "TesseractApiClient", FakeClient):
            self.assertIsNone(await probe.probe_tesseract("processor.local", 8090))
        self.assertEqual(FakeClient.init_args, ("processor.local", 8090))
        self.assertTrue(FakeClient.closed)

    async def test_rejects_non_object_response_and_closes_client(self):
        FakeClient.response = []
        with patch.object(probe, "TesseractApiClient", FakeClient):
            result = await probe.probe_tesseract("processor.local", 8090)
        self.assertIn("unexpected response", result)
        self.assertTrue(FakeClient.closed)

    async def test_returns_transport_error_and_closes_client(self):
        FakeClient.error = TesseractConnectionError("connection refused")
        with patch.object(probe, "TesseractApiClient", FakeClient):
            result = await probe.probe_tesseract("processor.local", 8090)
        self.assertIn("connection refused", result)
        self.assertTrue(FakeClient.closed)


if __name__ == "__main__":
    unittest.main()
