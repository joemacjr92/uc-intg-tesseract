"""Tests for playback and input/output signal sensor entities."""

import unittest
from unittest.mock import patch

from ucapi.sensor import Attributes, States
from ucapi_framework import SensorEntity

from intg_tesseract.config import TesseractConfig
from intg_tesseract.sensor import TesseractSensor, TesseractSignalSensor, create_sensors
from intg_tesseract.signal_parser import parse_info
from intg_tesseract.state_parser import parse_event_state


class FakeDevice:
    is_connected = True
    state = None
    signal_state = None


class SensorEntityTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.subscription_patch = patch.object(SensorEntity, "subscribe_to_device", lambda *_: None)
        self.subscription_patch.start()
        self.addCleanup(self.subscription_patch.stop)
        self.device = FakeDevice()
        self.config = TesseractConfig("test", "Test Tesseract", "processor.local")

    def test_registers_playback_and_signal_sensors(self):
        sensors = create_sensors(self.config, self.device)
        self.assertEqual(len(sensors), 22)
        self.assertEqual(len({sensor.id for sensor in sensors}), 22)
        self.assertEqual(sum(isinstance(sensor, TesseractSignalSensor) for sensor in sensors), 11)

    async def test_playback_sensor_publishes_current_state(self):
        self.device.state = parse_event_state({"source": "test.player"})
        sensor = TesseractSensor("sensor.test.source", "Source", self.device, "source")
        updates = []
        sensor.update = updates.append
        await sensor.sync_state()
        self.assertEqual(updates[-1][Attributes.STATE], States.ON)
        self.assertEqual(updates[-1][Attributes.VALUE], "test.player")

    async def test_signal_resolution_formats_dimensions(self):
        self.device.signal_state = parse_info({
            "input": {"width": 1280, "height": 720},
            "output": {"width": 3840, "height": 2160},
        })
        sensor = TesseractSignalSensor(
            "sensor.test.input_resolution", "Input Resolution", self.device, "input", "resolution"
        )
        updates = []
        sensor.update = updates.append
        await sensor.sync_state()
        self.assertEqual(updates[-1][Attributes.STATE], States.ON)
        self.assertEqual(updates[-1][Attributes.VALUE], "1280x720")

    async def test_missing_and_disconnected_values_have_correct_states(self):
        sensor = TesseractSensor("sensor.test.source", "Source", self.device, "source")
        updates = []
        sensor.update = updates.append
        await sensor.sync_state()
        self.assertEqual(updates[-1][Attributes.STATE], States.UNKNOWN)
        self.device.is_connected = False
        await sensor.sync_state()
        self.assertEqual(updates[-1][Attributes.STATE], States.UNAVAILABLE)


if __name__ == "__main__":
    unittest.main()
