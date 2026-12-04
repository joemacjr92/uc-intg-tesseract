"""Specifications for the user-facing Tesseract picture controls.

API values are converted to Remote-facing units using api_scale and api_offset.
For displayed value v, the API value is v / api_scale + api_offset.
"""

NUMBER_CONTROL_SPECS = {
    "brightness": {"label": "Brightness", "api_key": "bright_adj", "minimum": -5.0, "maximum": 5.0, "api_offset": 0.0, "api_scale": 1.0, "step": 1.0, "decimals": 1},
    "punch": {"label": "Punch", "api_key": "punch_adj", "minimum": -5.0, "maximum": 5.0, "api_offset": 0.0, "api_scale": 1.0, "step": 1.0, "decimals": 1},
    "highlights": {"label": "Highlights", "api_key": "hl_adj", "minimum": -5.0, "maximum": 5.0, "api_offset": 0.0, "api_scale": -1.0, "step": 1.0, "decimals": 1},
    "highlight_colour": {"label": "Highlight Colour", "api_key": "colour_adj", "minimum": -5.0, "maximum": 5.0, "api_offset": 0.0, "api_scale": 1.0, "step": 1.0, "decimals": 1},
    "shadows": {"label": "Shadows", "api_key": "shadow_adj", "minimum": -5.0, "maximum": 5.0, "api_offset": 0.0, "api_scale": 1.0, "step": 1.0, "decimals": 1},
    "depth": {"label": "Depth", "api_key": "depth_adj", "minimum": 0.0, "maximum": 5.0, "api_offset": 0.0, "api_scale": 1.0, "step": 0.5, "decimals": 1},
    "scene_brightness": {"label": "Scene Brightness", "api_key": "scene_bright", "minimum": -1.0, "maximum": 1.0, "api_offset": 0.0, "api_scale": 1.0, "step": 0.5, "decimals": 1},
    "midtone_scaling": {"label": "Mid-tone Scaling", "api_key": "avg_lum", "minimum": 1.0, "maximum": 5.0, "api_offset": -0.25, "api_scale": 4.0, "step": 1.0, "decimals": 0},
    "midtone_contrast": {"label": "Mid-tone Contrast", "api_key": "contrast", "minimum": 0.0, "maximum": 100.0, "api_offset": 0.0, "api_scale": 100.0, "step": 1.0, "decimals": 0},
    "highlight_brightness": {"label": "Highlight Brightness", "api_key": "hl_lift", "minimum": 0.0, "maximum": 40.0, "api_offset": 0.0, "api_scale": 100.0, "step": 1.0, "decimals": 0},
    "highlight_dimming": {"label": "Highlight Dimming", "api_key": "fall_hl_mod", "minimum": 0.0, "maximum": 100.0, "api_offset": 0.0, "api_scale": 100.0, "step": 1.0, "decimals": 0},
    "white_hot": {"label": "White-hot", "api_key": "white_hot", "minimum": 0.0, "maximum": 100.0, "api_offset": 0.0, "api_scale": 100.0, "step": 5.0, "decimals": 0},
    "clip_guard": {"label": "Clip Guard", "api_key": "clip_guard", "minimum": 0.0, "maximum": 200.0, "api_offset": 0.0, "api_scale": 100.0, "step": 1.0, "decimals": 0},
    "shadow_depth": {"label": "Shadow Depth", "api_key": "shadow_depth", "minimum": 0.0, "maximum": 50.0, "api_offset": 0.0, "api_scale": 100.0, "adjustment_direction": -1, "step": 1.0, "decimals": 0},
    "shadow_detail": {"label": "Shadow Detail", "api_key": "shadow_keep", "minimum": 0.0, "maximum": 50.0, "api_offset": 0.0, "api_scale": 1.0, "step": 0.1, "decimals": 1},
    "deep_lift": {"label": "Deep Lift", "api_key": "deep_lift", "minimum": -1.0, "maximum": 1.4, "api_offset": 0.0, "api_scale": 1.0, "step": 0.05, "decimals": 2},
    "black_floor_limit": {"label": "Auto Black Floor Limit", "api_key": "black_auto_nits", "minimum": 0.02, "maximum": 0.3, "api_offset": 0.0, "api_scale": 1.0, "step": 0.01, "decimals": 2},
    "black_floor_speed": {"label": "Auto Black Floor Speed", "api_key": "black_auto_s", "minimum": 0.25, "maximum": 8.0, "api_offset": 0.0, "api_scale": 1.0, "step": 0.25, "decimals": 2},
}
