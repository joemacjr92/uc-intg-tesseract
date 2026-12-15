import asyncio

import pytest
from ucapi.sensor import Attributes, States

from intg_tesseract import device
from intg_tesseract.config import TesseractConfig
from intg_tesseract.sensor import TesseractSignalSensor

INFO_RESPONSE = {
    "input": {
        "width": 1280,
        "height": 720,
        "fps": "59.963",
        "codec": "H.264",
        "decoder": "test-decoder",
        "hdr": "SDR",
        "fel": 0,
        "process": "test-process",
        "file": "test-file",
        "colour": "BT.709",
        "gamut": "BT.709",
    },
    "output": {
        "width": 3840,
        "height": 2160,
        "hz": "59.940",
        "vic": 97,
        "tmds_mhz": "593.41",
        "trim": "0",
        "mode": "2160p60hz",
        "format": "422,12bit",
        "signal": "SDR",
        "pq_sink": 1,
        "hdcp": {"authenticated": 1},
        "colour": "BT.2020",
        "gamut": "BT.709",
        "map": "BT.709 to BT.2020",
        "label": "BT.2020",
    },
}


class FakeClient:
    info_response = INFO_RESPONSE
    events_response = {"last": 0, "state": {"source": "com.example.player"}, "events": []}
    error = None
    info_error = None
    preset_response = {"presets": [{"name": "Profile 1"}, {"name": "Profile 2"}]}
    status_response = {
        "params": {
            "bright_adj": 0,
            "punch_adj": 0,
            "hl_adj": 0,
            "colour_adj": 0,
            "shadow_adj": 0,
            "depth_adj": 2.5,
            "aspect_force": 0,
        },
        "limits": {
            "bright_adj": [-5, 5],
            "punch_adj": [-5, 5],
            "hl_adj": [-5, 5],
            "colour_adj": [-5, 5],
            "shadow_adj": [-5, 5],
            "depth_adj": [0, 5],
            "aspect_force": [0, 3],
        },
    }
    requests = []
    info_requests = 0
    closed = False
    params_response = {"ok": True}

    def __init__(self, host, port):
        self.host = host
        self.port = port

    async def request(self, method, path, params=None, data=None):
        type(self).requests.append((method, path, params, data))
        if path == "presets" and method == "GET":
            return self.preset_response
        if path == "presets" and method == "POST":
            return {"ok": True}
        if path == "status" and method == "GET":
            return self.status_response
        if path == "params" and method == "POST":
            return self.params_response
        assert method == "GET"
        if path == "info":
            type(self).info_requests += 1
            if self.info_error:
                raise self.info_error
            return self.info_response
        if self.error:
            raise self.error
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
    FakeClient.info_response = INFO_RESPONSE
    FakeClient.events_response = {
        "last": 0,
        "state": {"source": "com.example.player"},
        "events": [],
    }
    FakeClient.error = None
    FakeClient.info_error = None
    FakeClient.preset_response = {"presets": [{"name": "Profile 1"}, {"name": "Profile 2"}]}
    FakeClient.status_response = {
        "params": {
            "bright_adj": 0,
            "punch_adj": 0,
            "hl_adj": 0,
            "colour_adj": 0,
            "shadow_adj": 0,
            "depth_adj": 2.5,
            "aspect_force": 0,
        },
        "limits": {
            "bright_adj": [-5, 5],
            "punch_adj": [-5, 5],
            "hl_adj": [-5, 5],
            "colour_adj": [-5, 5],
            "shadow_adj": [-5, 5],
            "depth_adj": [0, 5],
            "aspect_force": [0, 3],
        },
    }
    FakeClient.requests = []
    FakeClient.info_requests = 0
    FakeClient.closed = False
    FakeClient.params_response = {"ok": True}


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
    assert processor.signal_state.input.width == 1280
    assert processor.signal_state.output.width == 3840
    assert processor.presets == ["Profile 1", "Profile 2"]
    assert processor.selected_preset == ""
    assert processor.aspect_ratio == 0.0
    assert FakeClient.info_requests == 1

    await processor.disconnect()

    assert not processor.is_connected
    assert processor.signal_state is None
    assert FakeClient.closed


@pytest.mark.asyncio
async def test_signal_sensor_receives_initial_state_after_connect_and_reconnect(monkeypatch, device_config):
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)
    processor = device.TesseractDevice(device_config)
    sensor = TesseractSignalSensor(
        "sensor.tesseract_test.input_codec",
        "Input Codec",
        processor,
        "input",
        "codec",
    )
    updates = []
    sensor.update = updates.append

    assert await processor.connect()
    await asyncio.sleep(0)

    assert updates[-1][Attributes.STATE] == States.ON
    assert updates[-1][Attributes.VALUE] == "H.264"

    await processor.disconnect()
    await asyncio.sleep(0)

    assert updates[-1][Attributes.STATE] == States.UNAVAILABLE

    FakeClient.info_response = {
        **INFO_RESPONSE,
        "input": {**INFO_RESPONSE["input"], "codec": "HEVC"},
    }
    assert await processor.connect()
    await asyncio.sleep(0)

    assert updates[-1][Attributes.STATE] == States.ON
    assert updates[-1][Attributes.VALUE] == "HEVC"

    await processor.disconnect()


@pytest.mark.asyncio
async def test_load_preset_posts_only_after_explicit_selection(monkeypatch, device_config):
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)
    processor = device.TesseractDevice(device_config)

    assert await processor.connect()
    assert not any(method == "POST" for method, *_ in FakeClient.requests)

    assert await processor.load_preset("Profile 2")
    assert FakeClient.requests[-1] == (
        "POST",
        "presets",
        {"action": "load", "name": "Profile 2"},
        None,
    )
    assert processor.selected_preset == "Profile 2"

    request_count = len(FakeClient.requests)
    assert not await processor.load_preset("Not a saved profile")
    assert len(FakeClient.requests) == request_count

    await processor.disconnect()


@pytest.mark.asyncio
async def test_preset_list_failure_does_not_prevent_device_connection(monkeypatch, device_config):
    class PresetFailureClient(FakeClient):
        async def request(self, method, path, params=None, data=None):
            if path == "presets":
                raise RuntimeError("temporary preset endpoint failure")
            return await super().request(method, path, params, data)

    monkeypatch.setattr(device, "TesseractApiClient", PresetFailureClient)
    processor = device.TesseractDevice(device_config)

    assert await processor.connect()
    assert processor.is_connected
    assert processor.presets == []

    await processor.disconnect()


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
    assert FakeClient.info_requests == 1

    await processor.disconnect()


@pytest.mark.asyncio
async def test_info_refresh_updates_signal_state_without_affecting_playback(monkeypatch, device_config):
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)
    monkeypatch.setattr(device.time, "monotonic", lambda: 100.0)
    processor = device.TesseractDevice(device_config)

    assert await processor.connect()
    original_playback = processor.state

    monkeypatch.setattr(device.time, "monotonic", lambda: 131.0)
    FakeClient.info_response = {
        **INFO_RESPONSE,
        "input": {**INFO_RESPONSE["input"], "codec": "HEVC"},
    }
    await processor.poll_device()

    assert processor.signal_state.input.codec == "HEVC"
    assert processor.state == original_playback
    assert FakeClient.info_requests == 2

    await processor.disconnect()


@pytest.mark.asyncio
async def test_info_refresh_failure_retains_signal_and_playback_state(monkeypatch, device_config):
    from intg_tesseract.exceptions import TesseractConnectionError

    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)
    monkeypatch.setattr(device.time, "monotonic", lambda: 100.0)
    processor = device.TesseractDevice(device_config)

    assert await processor.connect()
    original_signal = processor.signal_state
    original_playback = processor.state

    monkeypatch.setattr(device.time, "monotonic", lambda: 131.0)
    FakeClient.info_error = TesseractConnectionError("temporary failure")
    await processor.poll_device()

    assert processor.signal_state == original_signal
    assert processor.state == original_playback
    assert FakeClient.info_requests == 2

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


@pytest.mark.asyncio
async def test_aspect_ratio_refreshes_from_status(monkeypatch, device_config):
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)
    monkeypatch.setattr(device.time, "monotonic", lambda: 100.0)
    processor = device.TesseractDevice(device_config)
    assert await processor.connect()
    assert processor.aspect_ratio == 0.0
    FakeClient.status_response = {
        **FakeClient.status_response,
        "params": {**FakeClient.status_response["params"], "aspect_force": 2.39},
    }
    monkeypatch.setattr(device.time, "monotonic", lambda: 161.0)
    await processor.poll_device()
    assert processor.aspect_ratio == 2.39
    await processor.disconnect()


@pytest.mark.asyncio
async def test_set_aspect_ratio_posts_only_selected_parameter(monkeypatch, device_config):
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)
    processor = device.TesseractDevice(device_config)
    assert await processor.connect()
    request_count = len(FakeClient.requests)
    assert await processor.set_aspect_ratio(2.39)
    assert FakeClient.requests[-1] == ("POST", "params", None, {"aspect_force": 2.39})
    assert len(FakeClient.requests) == request_count + 1
    assert processor.aspect_ratio == 2.39
    await processor.disconnect()


@pytest.mark.asyncio
async def test_set_aspect_ratio_rejects_unsupported_value_without_request(monkeypatch, device_config):
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)
    processor = device.TesseractDevice(device_config)
    assert await processor.connect()
    request_count = len(FakeClient.requests)
    assert not await processor.set_aspect_ratio(2.1)
    assert len(FakeClient.requests) == request_count
    assert processor.aspect_ratio == 0.0
    await processor.disconnect()


@pytest.mark.asyncio
async def test_set_aspect_ratio_api_rejection_preserves_current_value(monkeypatch, device_config):
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)
    processor = device.TesseractDevice(device_config)
    assert await processor.connect()
    FakeClient.params_response = {"ok": False, "error": "rejected"}
    assert not await processor.set_aspect_ratio(2.39)
    assert processor.aspect_ratio == 0.0
    await processor.disconnect()
