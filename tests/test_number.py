import pytest
from ucapi import StatusCodes
from ucapi.number import Attributes, Commands, States

from intg_tesseract.config import TesseractConfig
from intg_tesseract.device import TesseractDevice
from intg_tesseract.number import TesseractNumber, create_numbers

INFO_RESPONSE = {
    "input": {
        "width": 1920,
        "height": 1080,
        "fps": "23.976",
        "codec": "HEVC",
        "decoder": "test-decoder",
        "hdr": "HDR10",
        "fel": 0,
        "process": "test-process",
        "file": "test-file",
        "colour": "BT.2020",
        "gamut": "P3",
    },
    "output": {
        "width": 3840,
        "height": 2160,
        "hz": "23.976",
        "vic": 97,
        "tmds_mhz": "593.41",
        "trim": "0",
        "mode": "2160p24hz",
        "format": "444,12bit",
        "signal": "HDR10",
        "pq_sink": 1,
        "hdcp": {"authenticated": 1},
        "colour": "BT.2020",
        "gamut": "P3",
        "map": "BT.2020 to P3",
        "label": "P3",
    },
}

STATUS_RESPONSE = {
    "params": {
        "bright_adj": 0,
        "punch_adj": 0,
        "hl_adj": 0,
        "colour_adj": 0,
        "shadow_adj": 0,
        "depth_adj": 2.5,
    },
    "limits": {
        "bright_adj": [-5, 5],
        "punch_adj": [-5, 5],
        "hl_adj": [-5, 5],
        "colour_adj": [-5, 5],
        "shadow_adj": [-5, 5],
        "depth_adj": [0, 5],
    },
}


class FakeClient:
    requests = []
    status_response = STATUS_RESPONSE
    params_response = {"ok": True}
    status_error = None
    closed = False

    def __init__(self, host, port):
        self.host = host
        self.port = port

    async def request(self, method, path, params=None, data=None):
        type(self).requests.append((method, path, params, data))
        if path == "info":
            return INFO_RESPONSE
        if path == "events":
            return {"last": 0, "state": {"source": "test.player"}, "events": []}
        if path == "presets":
            return {"presets": []}
        if path == "status":
            if type(self).status_error:
                raise type(self).status_error
            return type(self).status_response
        if path == "params" and method == "POST":
            return type(self).params_response
        raise AssertionError(f"Unexpected API request: {method} {path}")

    async def close(self):
        type(self).closed = True


@pytest.fixture
def config():
    return TesseractConfig(
        identifier="tesseract_test",
        name="Test Tesseract",
        host="processor.local",
        port=8090,
    )


@pytest.fixture(autouse=True)
def reset_fake_client(monkeypatch):
    from intg_tesseract import device

    FakeClient.requests = []
    FakeClient.status_response = STATUS_RESPONSE
    FakeClient.params_response = {"ok": True}
    FakeClient.status_error = None
    FakeClient.closed = False
    monkeypatch.setattr(device, "TesseractApiClient", FakeClient)


@pytest.mark.asyncio
async def test_create_six_slider_number_entities(config):
    processor = TesseractDevice(config)
    entities = create_numbers(config, processor)

    assert len(entities) == 6
    assert all(isinstance(entity, TesseractNumber) for entity in entities)
    assert [entity.id for entity in entities] == [
        "number.tesseract_test.brightness",
        "number.tesseract_test.punch",
        "number.tesseract_test.highlights",
        "number.tesseract_test.highlight_colour",
        "number.tesseract_test.shadows",
        "number.tesseract_test.depth",
    ]


@pytest.mark.asyncio
async def test_connection_reads_controls_without_writing(config):
    processor = TesseractDevice(config)

    assert await processor.connect()
    assert processor.number_control("brightness").value == 0
    # Depth is read directly from /api/status on its native 0..5 scale.
    assert processor.number_control("depth").value == 2.5
    assert not any(method == "POST" for method, *_ in FakeClient.requests)

    await processor.disconnect()


@pytest.mark.asyncio
async def test_set_value_posts_only_the_selected_parameter(config):
    processor = TesseractDevice(config)
    assert await processor.connect()
    entity = create_numbers(config, processor)[0]

    result = await entity._handle_command(entity, Commands.SET_VALUE, {"value": 1.0})

    assert result == StatusCodes.OK
    assert FakeClient.requests[-1] == (
        "POST",
        "params",
        None,
        {"bright_adj": 1.0},
    )
    assert processor.number_control("brightness").value == 1.0

    await processor.disconnect()


@pytest.mark.asyncio
async def test_depth_value_uses_native_api_scale(config):
    processor = TesseractDevice(config)
    assert await processor.connect()
    entity = create_numbers(config, processor)[-1]

    result = await entity._handle_command(entity, Commands.SET_VALUE, {"value": 3.5})

    assert result == StatusCodes.OK
    assert FakeClient.requests[-1] == (
        "POST",
        "params",
        None,
        {"depth_adj": 3.5},
    )
    assert processor.number_control("depth").value == 3.5

    await processor.disconnect()


@pytest.mark.asyncio
async def test_connection_uses_current_values_from_status(config):
    FakeClient.status_response = {
        **STATUS_RESPONSE,
        "params": {
            "bright_adj": 2,
            "punch_adj": -1,
            "hl_adj": 3,
            "colour_adj": -2,
            "shadow_adj": 1,
            "depth_adj": 3.5,
        },
    }
    processor = TesseractDevice(config)

    assert await processor.connect()
    assert {
        key: processor.number_control(key).value
        for key in ("brightness", "punch", "highlights", "highlight_colour", "shadows", "depth")
    } == {
        "brightness": 2,
        "punch": -1,
        "highlights": 3,
        "highlight_colour": -2,
        "shadows": 1,
        "depth": 3.5,
    }
    assert not any(method == "POST" for method, *_ in FakeClient.requests)

    await processor.disconnect()


@pytest.mark.asyncio
async def test_increment_refreshes_current_value_before_writing(config):
    processor = TesseractDevice(config)
    assert await processor.connect()
    entity = create_numbers(config, processor)[0]
    FakeClient.requests.clear()

    result = await entity._handle_command(entity, Commands.INCREMENT, {"step": 1.0})

    assert result == StatusCodes.OK
    assert FakeClient.requests[0][0:2] == ("GET", "status")
    assert FakeClient.requests[-1] == ("POST", "params", None, {"bright_adj": 1.0})

    await processor.disconnect()


@pytest.mark.asyncio
async def test_depth_increment_uses_half_step(config):
    processor = TesseractDevice(config)
    assert await processor.connect()
    entity = create_numbers(config, processor)[-1]
    FakeClient.requests.clear()

    result = await entity._handle_command(entity, Commands.INCREMENT, {"step": 0.5})

    assert result == StatusCodes.OK
    assert FakeClient.requests[0][0:2] == ("GET", "status")
    assert FakeClient.requests[-1] == ("POST", "params", None, {"depth_adj": 3.0})

    await processor.disconnect()


@pytest.mark.asyncio
async def test_invalid_value_is_rejected_without_api_write(config):
    processor = TesseractDevice(config)
    assert await processor.connect()
    entity = create_numbers(config, processor)[0]
    request_count = len(FakeClient.requests)

    result = await entity._handle_command(entity, Commands.SET_VALUE, {"value": 5.05})

    assert result == StatusCodes.BAD_REQUEST
    assert len(FakeClient.requests) == request_count

    await processor.disconnect()


@pytest.mark.asyncio
async def test_api_rejection_does_not_update_entity_value(config):
    processor = TesseractDevice(config)
    assert await processor.connect()
    entity = create_numbers(config, processor)[0]
    FakeClient.params_response = {"ok": False, "error": "rejected"}

    result = await entity._handle_command(entity, Commands.SET_VALUE, {"value": 1.0})

    assert result == StatusCodes.SERVER_ERROR
    assert processor.number_control("brightness").value == 0

    await processor.disconnect()


@pytest.mark.asyncio
async def test_status_failure_does_not_prevent_connection(config):
    FakeClient.status_error = RuntimeError("status unavailable")
    processor = TesseractDevice(config)

    assert await processor.connect()
    assert processor.is_connected
    assert processor.number_control("brightness") is None
    assert not any(method == "POST" for method, *_ in FakeClient.requests)

    await processor.disconnect()


@pytest.mark.asyncio
async def test_number_entity_reports_unavailable_after_disconnect(config):
    processor = TesseractDevice(config)
    entity = create_numbers(config, processor)[0]
    updates = []
    entity.update = updates.append

    await entity.sync_state()
    assert updates[-1][Attributes.STATE] == States.UNAVAILABLE
    assert updates[-1][Attributes.VALUE] is None
