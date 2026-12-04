import pytest

from intg_monoprice_tesseract.config import DEFAULT_PORT, TesseractConfig


def test_default_port_matches_documented_api_port():
    config = TesseractConfig(identifier="tesseract_test", name="Tesseract", host="192.0.2.10")
    assert config.port == DEFAULT_PORT == 8090


@pytest.mark.parametrize("port", [0, 65536, -1, True, "8090"])
def test_invalid_ports_are_rejected(port):
    with pytest.raises(ValueError):
        TesseractConfig(identifier="test", name="Tesseract", host="processor", port=port)


def test_required_text_fields_are_validated():
    with pytest.raises(ValueError):
        TesseractConfig(identifier=" ", name="Tesseract", host="processor")
