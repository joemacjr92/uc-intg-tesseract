"""Tests for the Tesseract /api/info signal parser."""

import pytest

from intg_tesseract.signal_parser import parse_info


@pytest.fixture
def info_payload():
    return {
        "input": {
            "width": 1280,
            "height": 720,
            "fps": "59.963",
            "codec": "H.264",
            "decoder": "ammvdec_h264-00",
            "hdr": "SDR",
            "fel": 0,
            "process": "test-process",
            "file": "test-file",
            "colour": "BT.709",
            "gamut": "BT.709",
            "future_input_field": {"kept": True},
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
            "hdcp": {"mode": 22, "authenticated": 1},
            "colour": "BT.2020",
            "gamut": "BT.709",
            "map": "BT.709 to BT.2020",
            "label": "BT.2020",
        },
        "playing": True,
        "last": {"source": "preserved without interpretation"},
        "md_frames": 1,
        "future_root_field": "retained",
    }


def test_parse_info_keeps_input_and_output_separate(info_payload):
    state = parse_info(info_payload)

    assert state.input.width == 1280
    assert state.input.height == 720
    assert state.input.fps == "59.963"
    assert state.input.codec == "H.264"
    assert state.input.colour == "BT.709"
    assert state.output.width == 3840
    assert state.output.height == 2160
    assert state.output.hz == "59.940"
    assert state.output.mode == "2160p60hz"
    assert state.output.format == "422,12bit"
    assert state.output.colour == "BT.2020"


def test_parse_info_preserves_scalar_types_and_raw_payload(info_payload):
    state = parse_info(info_payload)

    assert state.input.width == 1280
    assert isinstance(state.input.width, int)
    assert state.input.fps == "59.963"
    assert state.raw_info == info_payload
    assert state.raw_info is not info_payload
    assert state.raw_info["input"]["future_input_field"] == {"kept": True}
    assert state.raw_info["future_root_field"] == "retained"
    assert state.raw_info["last"] == {"source": "preserved without interpretation"}


def test_parse_info_preserves_nested_hdcp_object(info_payload):
    state = parse_info(info_payload)

    assert state.output.hdcp == {"mode": 22, "authenticated": 1}
    assert state.output.hdcp is not info_payload["output"]["hdcp"]


@pytest.mark.parametrize("payload", [None, [], "info", 12, True])
def test_parse_info_rejects_non_object_payload(payload):
    with pytest.raises(ValueError, match="JSON object"):
        parse_info(payload)


@pytest.mark.parametrize(
    ("section", "value", "message"),
    [
        ("input", None, "input section"),
        ("input", [], "input section"),
        ("output", None, "output section"),
        ("output", "bad", "output section"),
    ],
)
def test_parse_info_requires_input_and_output_objects(info_payload, section, value, message):
    info_payload[section] = value
    with pytest.raises(ValueError, match=message):
        parse_info(info_payload)


@pytest.mark.parametrize("value", [[], {}, object()])
def test_parse_info_rejects_non_scalar_signal_fields(info_payload, value):
    info_payload["input"]["fps"] = value
    with pytest.raises(ValueError, match="input.fps"):
        parse_info(info_payload)


def test_parse_info_rejects_non_object_hdcp(info_payload):
    info_payload["output"]["hdcp"] = "unknown"
    with pytest.raises(ValueError, match="output.hdcp"):
        parse_info(info_payload)


def test_parse_info_keeps_missing_and_null_fields_unknown(info_payload):
    del info_payload["input"]["codec"]
    info_payload["output"]["mode"] = None

    state = parse_info(info_payload)

    assert state.input.codec is None
    assert state.output.mode is None
