"""Specifications for the six user-facing Tesseract tone-mapping controls.

The API and Remote both use Depth on a 0..5 scale, with 2.5 as its midpoint.
"""

NUMBER_CONTROL_SPECS = {
    "brightness": {
        "label": "Brightness",
        "api_key": "bright_adj",
        "minimum": -5.0,
        "maximum": 5.0,
        "api_offset": 0.0,
        "step": 1.0,
        "decimals": 1,
    },
    "punch": {
        "label": "Punch",
        "api_key": "punch_adj",
        "minimum": -5.0,
        "maximum": 5.0,
        "api_offset": 0.0,
        "step": 1.0,
        "decimals": 1,
    },
    "highlights": {
        "label": "Highlights",
        "api_key": "hl_adj",
        "minimum": -5.0,
        "maximum": 5.0,
        "api_offset": 0.0,
        "step": 1.0,
        "decimals": 1,
    },
    "highlight_colour": {
        "label": "Highlight Colour",
        "api_key": "colour_adj",
        "minimum": -5.0,
        "maximum": 5.0,
        "api_offset": 0.0,
        "step": 1.0,
        "decimals": 1,
    },
    "shadows": {
        "label": "Shadows",
        "api_key": "shadow_adj",
        "minimum": -5.0,
        "maximum": 5.0,
        "api_offset": 0.0,
        "step": 1.0,
        "decimals": 1,
    },
    "depth": {
        "label": "Depth",
        "api_key": "depth_adj",
        "minimum": 0.0,
        "maximum": 5.0,
        "api_offset": 0.0,
        "step": 0.5,
        "decimals": 1,
    },
}
