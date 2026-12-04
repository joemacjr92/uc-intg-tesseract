from types import SimpleNamespace

import pytest
from ucapi.select import Attributes, States

from intg_tesseract.config import TesseractConfig
from intg_tesseract.device import TesseractDevice
from intg_tesseract.selector import TesseractProfileSelect, create_selects


def make_config():
    return TesseractConfig(
        identifier="tesseract_test",
        name="Test Tesseract",
        host="processor.local",
        port=8090,
    )


@pytest.mark.asyncio
async def test_create_profile_select():
    processor = TesseractDevice(make_config())
    entities = create_selects(make_config(), processor)

    assert len(entities) == 1
    assert isinstance(entities[0], TesseractProfileSelect)
    assert entities[0].id == "select.tesseract_test.load_profile"


@pytest.mark.asyncio
async def test_profile_select_syncs_available_options_without_loading():
    processor = TesseractDevice(make_config())
    entity = create_selects(make_config(), processor)[0]
    entity._device = SimpleNamespace(
        is_connected=True,
        presets=["Profile 1", "Profile 2"],
        selected_preset="",
    )
    updates = []
    entity.update = updates.append

    await entity.sync_state()

    assert updates[-1][Attributes.STATE] == States.ON
    assert updates[-1][Attributes.OPTIONS] == ["Profile 1", "Profile 2"]
    assert updates[-1][Attributes.CURRENT_OPTION] == ""
