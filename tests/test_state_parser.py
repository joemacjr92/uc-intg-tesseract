import pytest

from intg_tesseract.state_parser import parse_event_state, parse_status


def test_status_parser_preserves_unrecognized_fields_without_interpreting_them():
    payload = {"example": {"future_field": [1, 2, 3]}}
    state = parse_status(payload)
    assert state.raw_status == payload
    assert state.raw_status is not payload


@pytest.mark.parametrize("payload", [None, [], "status", 12, True])
def test_status_parser_rejects_non_object_payloads(payload):
    with pytest.raises(ValueError, match="JSON object"):
        parse_status(payload)


def test_event_state_parser_maps_documented_playback_fields_and_preserves_raw_payload():
    payload = {
        "source": "org.xbmc.kodi.fel",
        "playing": "yes",
        "hdr": "Dolby Vision",
        "output": "2160p24hz 444,12bit",
        "aspect": "1.78",
        "dtm": "off",
        "res": "2160p",
        "fps": "23.976",
        "allm": "no",
        "paused": "yes",
        "watching": "yes",
        "future_field": "retained",
    }

    state = parse_event_state(payload)

    assert state.source == "org.xbmc.kodi.fel"
    assert state.hdr == "Dolby Vision"
    assert state.fps == "23.976"
    assert state.paused == "yes"
    assert state.raw_status == payload
    assert state.raw_status is not payload


def test_event_state_parser_preserves_missing_and_null_values_as_unknown():
    state = parse_event_state({"source": None, "playing": "no"})

    assert state.source is None
    assert state.playing == "no"
    assert state.hdr is None


@pytest.mark.parametrize("value", [True, [], {}, object()])
def test_event_state_parser_rejects_non_scalar_values(value):
    with pytest.raises(ValueError, match="scalar"):
        parse_event_state({"fps": value})
