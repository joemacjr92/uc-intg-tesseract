"""Specifications for the six user-facing Tesseract tone-mapping controls.

The API stores Depth on a 0..5 scale with 2.5 as its neutral midpoint.
The Remote presents it as a signed adjustment so neutral is displayed as 0.
"""

NUMBER_CONTROL_SPECS = {
    "brightness": {
        "label": "Brightness",
        "api_key": "bright_adj",
        "minimum": -5.0,
        "maximum": 5.0,
        "api_offset": 0.0,
        "step": 0.1,
        "decimals": 1,
    },
    "punch": {
        "label": "Punch",
        "api_key": "punch_adj",
        "minimum": -5.0,
        "maximum": 5.0,
        "api_offset": 0.0,
        "step": 0.1,
        "decimals": 1,
    },
    "highlights": {
        "label": "Highlights",
        "api_key": "hl_adj",
        "minimum": -5.0,
        "maximum": 5.0,
        "api_offset": 0.0,
        "step": 0.1,
        "decimals": 1,
    },
    "highlight_colour": {
        "label": "Highlight Colour",
        "api_key": "colour_adj",
        "minimum": -5.0,
        "maximum": 5.0,
        "api_offset": 0.0,
        "step": 0.1,
        "decimals": 1,
    },
    "shadows": {
        "label": "Shadows",
        "api_key": "shadow_adj",
        "minimum": -5.0,
        "maximum": 5.0,
        "api_offset": 0.0,
        "step": 0.1,
        "decimals": 1,
    },
    "depth": {
        "label": "Depth",
        "api_key": "depth_adj",
        "minimum": -2.5,
        "maximum": 2.5,
        "api_offset": 2.5,
        "step": 0.1,
        "decimals": 1,
    },
}
