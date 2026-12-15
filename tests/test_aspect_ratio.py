"""Tests for Tesseract aspect-ratio status parsing and option mapping."""

from intg_tesseract.aspect_ratio import (
    ASPECT_RATIO_OPTIONS,
    aspect_ratio_option,
    parse_aspect_force,
)


def test_parse_aspect_force_from_status():
    assert parse_aspect_force({"params": {"aspect_force": 2.39}}) == 2.39
    assert parse_aspect_force({"params": {"aspect_force": 0}}) == 0.0


def test_parse_aspect_force_missing_or_invalid_is_unknown():
    assert parse_aspect_force({}) is None
    assert parse_aspect_force({"params": {}}) is None
    assert parse_aspect_force({"params": {"aspect_force": True}}) is None
    assert parse_aspect_force({"params": {"aspect_force": "2.39"}}) is None


def test_aspect_ratio_option_maps_supported_values():
    assert ASPECT_RATIO_OPTIONS == [
        "Auto", "1.78:1", "1.85:1", "2.00:1", "2.20:1", "2.39:1", "2.76:1"
    ]
    assert aspect_ratio_option(0.0) == "Auto"
    assert aspect_ratio_option(2.2) == "2.20:1"
    assert aspect_ratio_option(2.39) == "2.39:1"


def test_aspect_ratio_option_does_not_guess_unknown_values():
    assert aspect_ratio_option(None) == ""
    assert aspect_ratio_option(2.1) == ""
