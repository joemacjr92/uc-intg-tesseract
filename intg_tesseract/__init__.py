"""Tesseract VP integration for Unfolded Circle Remote."""

import asyncio
import json
import logging
import os
from pathlib import Path

from ucapi import DeviceStates
from ucapi_framework import BaseConfigManager, get_config_path

from intg_tesseract.config import TesseractConfig
from intg_tesseract.driver import TesseractDriver
from intg_tesseract.setup_flow import TesseractSetupFlow

try:
    _DRIVER_PATH = Path(__file__).parent.parent / "driver.json"
    with _DRIVER_PATH.open(encoding="utf-8") as driver_file:
        __version__ = json.load(driver_file).get("version", "0.0.0")
except (OSError, json.JSONDecodeError):
    __version__ = "0.0.0"

_LOG = logging.getLogger(__name__)


async def main() -> None:
    """Initialize the UC API, restore configured devices, and keep the driver alive."""
    level = os.getenv("UC_LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s",
    )
    _LOG.info("Starting Tesseract VP integration v%s", __version__)

    driver = TesseractDriver()
    config_path = get_config_path(driver.api.config_dir_path or "")
    config_manager = BaseConfigManager(
        config_path,
        add_handler=driver.on_device_added,
        remove_handler=driver.on_device_removed,
        config_class=TesseractConfig,
    )
    driver.config_manager = config_manager

    setup_handler = TesseractSetupFlow.create_handler(driver)
    driver_path = Path(__file__).parent.parent / "driver.json"
    await driver.api.init(str(driver_path.resolve()), setup_handler)
    await driver.register_all_device_instances(connect=False)

    device_count = len(list(config_manager.all()))
    await driver.api.set_device_state(
        DeviceStates.CONNECTED if device_count else DeviceStates.DISCONNECTED
    )
    _LOG.info("Tesseract VP integration started with %d configured device(s)", device_count)
    await asyncio.Future()
