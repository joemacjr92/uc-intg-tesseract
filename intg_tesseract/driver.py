"""Unfolded Circle driver registration for Tesseract VP."""

from ucapi_framework import BaseIntegrationDriver

from intg_tesseract.config import TesseractConfig
from intg_tesseract.device import TesseractDevice
from intg_tesseract.dtm_button import create_dtm_preset_buttons
from intg_tesseract.native_button import create_native_buttons
from intg_tesseract.number import create_numbers
from intg_tesseract.sensor import create_sensors
from intg_tesseract.selector import create_aspect_ratio_selects


class TesseractDriver(BaseIntegrationDriver[TesseractDevice, TesseractConfig]):
    """Tesseract VP integration driver."""

    def __init__(self):
        super().__init__(
            device_class=TesseractDevice,
            entity_classes=[
                lambda config, device: [
                    *create_sensors(config, device),
                    *create_dtm_preset_buttons(config, device),
                    *create_native_buttons(config, device),
                    *create_numbers(config, device),
                    *create_aspect_ratio_selects(config, device),
                ]
            ],
            driver_id="tesseract_vp",
        )
