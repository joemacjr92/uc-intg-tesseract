import pytest

from intg_tesseract import device
from intg_tesseract.config import TesseractConfig


class FakeClient:
    info_response = {"firmware": "test"}
    events_response = {"last": 0, "state": {"source": "com.example.player"}, "events": []}
    error = None
    closed = False

    def __init__(self, host, port):
        self.host = host
        self.port = port

    async def request(self, method, path, params=None):
        assert method == "GET"
        if self.error:
            raise self.error
        if path == "info":
            assert params is None
            return self.info_response
        if path == "events":
            assert params in ({"since": 0}, {"since": self.events_response["last"]})
            return self.events_response
        raise AssertionError(f"Unexpected API path: {path}")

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


@pytest.fixture(autouse=True)
def reset_fake_client():
    FakeClient.info_response = {"firmware": "test"}
    FakeClient.events_response = {
        "last": 0,
        "state": {"source": "com.example.player"},
        "events": [],
    }
    FakeClient.error = None
    FakeClient.closed = False


@pytest.mark.asyncio
async def test_device_connect_and_disconnect(monkeypatch, device_config):
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)

    processor = device.TesseractDevice(device_config)

    assert processor.identifier == "tesseract_test"
    assert processor.name == "Test Tesseract"
    assert processor.address == "processor.local"
    assert processor.log_id == "Test Tesseract"
    assert await processor.connect()
    assert processor.is_connected
    assert processor.state.source == "com.example.player"

    await processor.disconnect()

    assert not processor.is_connected
    assert FakeClient.closed


@pytest.mark.asyncio
async def test_device_polls_incremental_state(monkeypatch, device_config):
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)
    processor = device.TesseractDevice(device_config)

    assert await processor.connect()
    assert processor.state.source == "com.example.player"

    FakeClient.events_response = {
        "last": 1,
        "state": {"source": "org.xbmc.kodi.fel", "playing": "yes"},
        "events": [{"id": 1, "type": "source", "value": "org.xbmc.kodi.fel"}],
    }
    await processor.poll_device()

    assert processor.state.source == "org.xbmc.kodi.fel"
    assert processor.state.playing == "yes"
    assert processor._event_cursor == 1

    await processor.disconnect()


@pytest.mark.asyncio
async def test_device_rejects_unexpected_info_response(monkeypatch, device_config):
    FakeClient.info_response = []
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)

    processor = device.TesseractDevice(device_config)

    assert not await processor.connect()
    assert not processor.is_connected

    await processor.disconnect()
    assert FakeClient.closed


@pytest.mark.asyncio
async def test_device_rejects_malformed_events_response(monkeypatch, device_config):
    FakeClient.events_response = {"last": "invalid", "state": {}, "events": []}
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
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)

    processor = device.TesseractDevice(device_config)

    assert not await processor.connect()
    assert not processor.is_connected

    await processor.disconnect()
    assert FakeClient.closed
