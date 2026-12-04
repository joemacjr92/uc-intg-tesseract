import pytest

from intg_monoprice_tesseract.state_parser import parse_status


def test_status_parser_preserves_unrecognized_fields_without_interpreting_them():
    payload = {"example": {"future_field": [1, 2, 3]}}
    state = parse_status(payload)
    assert state.raw_status == payload
    assert state.raw_status is not payload


@pytest.mark.parametrize("payload", [None, [], "status", 12, True])
def test_status_parser_rejects_non_object_payloads(payload):
    with pytest.raises(ValueError, match="JSON object"):
        parse_status(payload)
