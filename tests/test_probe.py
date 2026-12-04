import pytest

from intg_tesseract import probe


class FakeClient:
    response = {"source": {}}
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


@pytest.mark.asyncio
async def test_probe_accepts_json_object(monkeypatch):
    FakeClient.response = {"source": {}}
    FakeClient.error = None
    FakeClient.closed = False
    monkeypatch.setattr(probe, "TesseractApiClient", FakeClient)

    assert await probe.probe_tesseract("processor.local", 8090) is None
    assert FakeClient.closed


@pytest.mark.asyncio
async def test_probe_rejects_non_object_response(monkeypatch):
    FakeClient.response = []
    FakeClient.error = None
    monkeypatch.setattr(probe, "TesseractApiClient", FakeClient)

    assert "unexpected response" in await probe.probe_tesseract("processor.local", 8090)


@pytest.mark.asyncio
async def test_probe_returns_transport_error(monkeypatch):
    from intg_tesseract.exceptions import TesseractConnectionError

    FakeClient.error = TesseractConnectionError("connection refused")
    monkeypatch.setattr(probe, "TesseractApiClient", FakeClient)

    assert "connection refused" in await probe.probe_tesseract("processor.local", 8090)
    FakeClient.error = None
