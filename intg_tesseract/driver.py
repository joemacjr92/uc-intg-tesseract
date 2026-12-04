"""Unfolded Circle driver registration for Tesseract VP."""

from ucapi_framework import BaseIntegrationDriver

from intg_tesseract.config import TesseractConfig
from intg_tesseract.device import TesseractDevice


class TesseractDriver(BaseIntegrationDriver[TesseractDevice, TesseractConfig]):
    """Integration driver; entities will be registered in later milestones."""

    def __init__(self):
        super().__init__(
            device_class=TesseractDevice,
            entity_classes=[],
            driver_id="tesseract_vp",
            require_connection_before_registry=True,
        )
