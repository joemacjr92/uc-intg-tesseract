import pytest

from intg_tesseract.number_parser import parse_number_controls


STATUS_RESPONSE = {
    "params": {
        "bright_adj": 0,
        "punch_adj": 1.2,
        "hl_adj": -0.5,
        "colour_adj": 0.3,
        "shadow_adj": -1,
        "depth_adj": 2.5,
    },
    "limits": {
        "bright_adj": [-5, 5],
        "punch_adj": [-5, 5],
        "hl_adj": [-5, 5],
        "colour_adj": [-5, 5],
        "shadow_adj": [-5, 5],
        "depth_adj": [0, 5],
    },
}


def test_parse_number_controls_and_depth_neutral_offset():
    controls = parse_number_controls(STATUS_RESPONSE)

    assert len(controls) == 6
    assert controls["brightness"].value == 0
    assert controls["punch"].value == 1.2
    assert controls["highlights"].value == -0.5
    assert controls["highlight_colour"].value == 0.3
    assert controls["shadows"].value == -1
    assert controls["depth"].value == 0
    assert controls["depth"].minimum == -2.5
    assert controls["depth"].maximum == 2.5


def test_parse_number_controls_omits_missing_or_invalid_individual_values():
    response = {
        **STATUS_RESPONSE,
        "params": {
            **STATUS_RESPONSE["params"],
            "bright_adj": True,
        },
    }

    controls = parse_number_controls(response)

    assert "brightness" not in controls
    assert "punch" in controls


@pytest.mark.parametrize(
    "response",
    [
        None,
        [],
        {},
        {"params": {}, "limits": None},
    ],
)
def test_parse_number_controls_rejects_malformed_status(response):
    with pytest.raises(ValueError):
        parse_number_controls(response)
