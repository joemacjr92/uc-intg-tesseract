import asyncio

import pytest

from intg_monoprice_tesseract.api_client import TesseractApiClient


def test_api_base_url_uses_documented_default_port():
    client = TesseractApiClient("192.0.2.10")
    assert client.base_url == "http://192.0.2.10:8090/api/"


def test_api_base_url_accepts_custom_port():
    client = TesseractApiClient("tesseract.local", port=18090)
    assert client.base_url == "http://tesseract.local:18090/api/"


@pytest.mark.parametrize("method", ["PUT", "DELETE", "PATCH", ""])
def test_unsupported_http_methods_are_rejected_before_io(method):
    client = TesseractApiClient("processor")
    with pytest.raises(ValueError):
        asyncio.run(client.request(method, "info"))


@pytest.mark.parametrize("path", ["", "/status", "../status", "http://example.com"])
def test_unsafe_or_empty_paths_are_rejected_before_io(path):
    client = TesseractApiClient("processor")

    async def invoke():
        with pytest.raises(ValueError):
            await client.request("GET", path)

    asyncio.run(invoke())
