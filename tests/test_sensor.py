"""Tests for Tesseract playback and signal sensor registration."""

import pytest
from ucapi.sensor import Attributes, States
from ucapi_framework import SensorEntity

from intg_tesseract.config import TesseractConfig
from intg_tesseract.sensor import TesseractSignalSensor, create_sensors
from intg_tesseract.signal_parser import parse_info


class FakeDevice:
    is_connected = True
    state = None
    signal_state = None


@pytest.fixture(autouse=True)
def disable_device_subscription(monkeypatch):
    monkeypatch.setattr(SensorEntity, "subscribe_to_device", lambda self, device: None)


@pytest.fixture
def config():
    return TesseractConfig(
        identifier="tesseract_test",
        name="Test Tesseract",
        host="processor.local",
        port=8090,
    )


@pytest.fixture
def signal_device():
    device = FakeDevice()
    device.signal_state = parse_info(
        {
            "input": {
                "width": 1280,
                "height": 720,
                "fps": "59.963",
                "codec": "H.264",
                "hdr": "SDR",
                "colour": "BT.709",
                "gamut": "BT.709",
            },
            "output": {
                "width": 3840,
                "height": 2160,
                "mode": "2160p60hz",
                "format": "422,12bit",
                "signal": "SDR",
                "colour": "BT.2020",
                "gamut": "BT.709",
            },
        }
    )
    return device


def test_create_sensors_registers_22_unique_entities(config):
    sensors = create_sensors(config, FakeDevice())

    assert len(sensors) == 22
    signal_sensors = [sensor for sensor in sensors if isinstance(sensor, TesseractSignalSensor)]
    assert len(signal_sensors) == 11
    assert {sensor._state_key for sensor in signal_sensors} >= {
        "resolution",
        "fps",
        "codec",
        "hdr",
        "colour",
        "gamut",
        "mode",
        "format",
        "signal",
    }


@pytest.mark.asyncio
async def test_input_resolution_sensor_formats_dimensions(signal_device):
    sensor = TesseractSignalSensor(
        "sensor.test.input_resolution", "Input Resolution", signal_device, "input", "resolution"
    )
    updates = []
    sensor.update = updates.append

    await sensor.sync_state()

    assert updates[-1][Attributes.STATE] == States.ON
    assert updates[-1][Attributes.VALUE] == "1280x720"


@pytest.mark.asyncio
async def test_signal_sensor_reads_output_section(signal_device):
    sensor = TesseractSignalSensor(
        "sensor.test.output_colour", "Output Colour", signal_device, "output", "colour"
    )
    updates = []
    sensor.update = updates.append

    await sensor.sync_state()

    assert updates[-1][Attributes.STATE] == States.ON
    assert updates[-1][Attributes.VALUE] == "BT.2020"


@pytest.mark.asyncio
async def test_signal_sensor_reports_unknown_for_missing_value(signal_device):
    signal_device.signal_state = parse_info({"input": {}, "output": {}})
    sensor = TesseractSignalSensor(
        "sensor.test.input_codec", "Input Codec", signal_device, "input", "codec"
    )
    updates = []
    sensor.update = updates.append

    await sensor.sync_state()

    assert updates[-1][Attributes.STATE] == States.UNKNOWN
    assert updates[-1][Attributes.VALUE] == ""


@pytest.mark.asyncio
async def test_signal_sensor_reports_unavailable_when_disconnected(signal_device):
    signal_device.is_connected = False
    sensor = TesseractSignalSensor(
        "sensor.test.input_codec", "Input Codec", signal_device, "input", "codec"
    )
    updates = []
    sensor.update = updates.append

    await sensor.sync_state()

    assert updates[-1][Attributes.STATE] == States.UNAVAILABLE
    assert updates[-1][Attributes.VALUE] == ""
