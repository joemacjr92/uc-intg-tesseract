import pytest

from intg_tesseract.preset_parser import parse_presets


def test_parse_presets_from_named_objects():
    assert parse_presets(
        {"presets": [{"name": "Profile 1", "params": {}}, {"name": "Profile 2", "params": {}}]}
    ) == ["Profile 1", "Profile 2"]


def test_parse_presets_from_name_list():
    assert parse_presets({"presets": ["Profile 1", "Profile 2"]}) == ["Profile 1", "Profile 2"]


def test_parse_presets_from_name_mapping():
    assert parse_presets({"presets": {"Profile 1": {}, "Profile 2": {}}}) == ["Profile 1", "Profile 2"]


def test_parse_presets_removes_blank_and_duplicate_names():
    assert parse_presets({"presets": [{"name": " Profile 1 "}, {"name": "Profile 1"}, {"name": " "}]}) == [
        "Profile 1"
    ]


@pytest.mark.parametrize("response", [None, [], {}, {"presets": "invalid"}, {"presets": [None]}])
def test_parse_presets_rejects_malformed_responses(response):
    with pytest.raises(ValueError):
        parse_presets(response)
