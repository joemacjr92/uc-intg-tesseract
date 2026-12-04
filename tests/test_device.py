import pytest

from intg_tesseract import device
from intg_tesseract.config import TesseractConfig


class FakeClient:
    response = {"firmware": "test"}
    error = None
    closed = False

    def __init__(self, host, port):
        self.host = host
        self.port = port

    async def request(self, method, path):
        assert method == "GET"
        assert path == "info"
        if self.error:
            raise self.error
        return self.response

    async def close(self):
        type(self).closed = True


@pytest.fixture
def device_config():
    return TesseractConfig(
        identifier="tesseract_test",
        name="Test Tesseract",
        host="processor.local",
        port=8090,
    )


@pytest.mark.asyncio
async def test_device_connect_and_disconnect(monkeypatch, device_config):
    FakeClient.response = {"firmware": "test"}
    FakeClient.error = None
    FakeClient.closed = False
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)

    processor = device.TesseractDevice(device_config)

    assert processor.identifier == "tesseract_test"
    assert processor.name == "Test Tesseract"
    assert processor.address == "processor.local"
    assert processor.log_id == "Test Tesseract"
    assert await processor.connect()
    assert processor.is_connected

    await processor.disconnect()

    assert not processor.is_connected
    assert FakeClient.closed


@pytest.mark.asyncio
async def test_device_rejects_unexpected_info_response(monkeypatch, device_config):
    FakeClient.response = []
    FakeClient.error = None
    FakeClient.closed = False
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)

    processor = device.TesseractDevice(device_config)

    assert not await processor.connect()
    assert not processor.is_connected

    await processor.disconnect()
    assert FakeClient.closed


@pytest.mark.asyncio
async def test_device_connection_failure(monkeypatch, device_config):
    from intg_tesseract.exceptions import TesseractConnectionError

    FakeClient.error = TesseractConnectionError("connection refused")
    FakeClient.closed = False
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)

    processor = device.TesseractDevice(device_config)

    assert not await processor.connect()
    assert not processor.is_connected

    await processor.disconnect()
    assert FakeClient.closed
    FakeClient.error = None
