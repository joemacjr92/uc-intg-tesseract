from types import SimpleNamespace

import pytest
from ucapi import StatusCodes
from ucapi.select import Attributes, Commands, States

from intg_tesseract.config import TesseractConfig
from intg_tesseract.device import TesseractDevice
from intg_tesseract.selector import (
    TesseractAspectRatioSelect,
    TesseractProfileSelect,
    create_aspect_ratio_selects,
    create_selects,
)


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


@pytest.mark.asyncio
async def test_create_aspect_ratio_select():
    processor = TesseractDevice(make_config())
    entities = create_aspect_ratio_selects(make_config(), processor)
    assert len(entities) == 1
    assert isinstance(entities[0], TesseractAspectRatioSelect)
    assert entities[0].id == "select.tesseract_test.aspect_ratio"


@pytest.mark.asyncio
async def test_aspect_ratio_select_syncs_authoritative_value():
    entity = create_aspect_ratio_selects(make_config(), TesseractDevice(make_config()))[0]
    entity._device = SimpleNamespace(is_connected=True, aspect_ratio=2.39)
    updates = []
    entity.update = updates.append
    await entity.sync_state()
    assert updates[-1][Attributes.STATE] == States.ON
    assert updates[-1][Attributes.OPTIONS] == [
        "Auto",
        "1.78:1",
        "1.85:1",
        "2.00:1",
        "2.20:1",
        "2.39:1",
        "2.76:1",
    ]
    assert updates[-1][Attributes.CURRENT_OPTION] == "2.39:1"


@pytest.mark.asyncio
async def test_aspect_ratio_select_unknown_value_does_not_guess():
    entity = create_aspect_ratio_selects(make_config(), TesseractDevice(make_config()))[0]
    entity._device = SimpleNamespace(is_connected=True, aspect_ratio=2.1)
    updates = []
    entity.update = updates.append
    await entity.sync_state()
    assert updates[-1][Attributes.CURRENT_OPTION] == ""


@pytest.mark.asyncio
async def test_aspect_ratio_select_command_maps_label_to_api_value():
    calls = []
    async def set_aspect_ratio(value):
        calls.append(value)
        return True
    entity = create_aspect_ratio_selects(make_config(), TesseractDevice(make_config()))[0]
    entity._device = SimpleNamespace(is_connected=True, set_aspect_ratio=set_aspect_ratio)
    result = await entity._handle_command(entity, Commands.SELECT_OPTION, {"option": "2.20:1"})
    assert result == StatusCodes.OK
    assert calls == [2.2]


@pytest.mark.asyncio
async def test_aspect_ratio_select_rejects_unknown_option():
    entity = create_aspect_ratio_selects(make_config(), TesseractDevice(make_config()))[0]
    entity._device = SimpleNamespace(is_connected=True)
    result = await entity._handle_command(entity, Commands.SELECT_OPTION, {"option": "2.10:1"})
    assert result == StatusCodes.BAD_REQUEST
