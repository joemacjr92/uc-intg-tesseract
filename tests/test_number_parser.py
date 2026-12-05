"""Tests for parsing Tesseract picture Number controls."""

import unittest

from intg_tesseract.number_parser import parse_number_controls
from intg_tesseract.number_specs import NUMBER_CONTROL_SPECS


class NumberParserTests(unittest.TestCase):
    def test_parses_all_picture_controls_and_converts_percentages(self):
        response = {
            "params": {
                "bright_adj": 0, "punch_adj": 4, "hl_adj": 2, "colour_adj": 0,
                "shadow_adj": 0, "depth_adj": 2.5, "scene_bright": 0,
                "avg_lum": 0.5, "contrast": 0, "pop": 0.2, "hl_lift": 0.2,
                "fall_hl_mod": 0.8, "white_hot": 0.6, "clip_guard": 0.65,
                "shadow_depth": 0.183, "shadow_keep": 2.06663, "deep_lift": 0.7,
                "black_auto_nits": 0.1, "black_auto_s": 2,
            },
            "limits": {
                "bright_adj": [-5, 5], "punch_adj": [-5, 5], "hl_adj": [-5, 5],
                "colour_adj": [-5, 5], "shadow_adj": [-5, 5], "depth_adj": [0, 5],
                "scene_bright": [-1, 1], "avg_lum": [0, 1], "contrast": [0, 1], "pop": [-0.3, 0.3],
                "hl_lift": [0, 0.4], "fall_hl_mod": [0, 1], "white_hot": [0, 1],
                "clip_guard": [0, 2], "shadow_depth": [0, 0.5], "shadow_keep": [0, 50],
                "deep_lift": [-1, 1.4], "black_auto_nits": [0.02, 0.3],
                "black_auto_s": [0.25, 8],
            },
        }

        controls = parse_number_controls(response)

        self.assertEqual(len(controls), 18)
        self.assertEqual(controls["midtone_scaling"].value, 3)
        self.assertEqual(controls["highlights"].value, -2)
        self.assertEqual(controls["highlights"].minimum, -5)
        self.assertEqual(controls["highlights"].maximum, 5)
        self.assertEqual(NUMBER_CONTROL_SPECS["highlights"]["api_scale"], -1.0)
        self.assertEqual(controls["midtone_scaling"].minimum, 1)
        self.assertEqual(controls["midtone_scaling"].maximum, 5)
        self.assertEqual(NUMBER_CONTROL_SPECS["scene_brightness"]["step"], 0.05)
        self.assertEqual(NUMBER_CONTROL_SPECS["scene_brightness"]["decimals"], 2)
        self.assertEqual(NUMBER_CONTROL_SPECS["midtone_scaling"]["step"], 1.0)
        self.assertEqual(NUMBER_CONTROL_SPECS["midtone_scaling"]["decimals"], 0)
        self.assertEqual(NUMBER_CONTROL_SPECS["midtone_scaling"]["api_scale"], 4.0)
        self.assertEqual(NUMBER_CONTROL_SPECS["midtone_scaling"]["api_offset"], -0.25)
        self.assertEqual(NUMBER_CONTROL_SPECS["depth"]["step"], 0.5)
        self.assertEqual(NUMBER_CONTROL_SPECS["shadow_detail"]["step"], 0.1)
        self.assertEqual(NUMBER_CONTROL_SPECS["deep_lift"]["step"], 0.05)
        self.assertEqual(NUMBER_CONTROL_SPECS["black_floor_limit"]["step"], 0.01)
        self.assertEqual(NUMBER_CONTROL_SPECS["black_floor_speed"]["step"], 0.25)
        self.assertEqual(NUMBER_CONTROL_SPECS["white_hot"]["step"], 5.0)
        self.assertEqual(controls["midtone_contrast"].value, 20)
        self.assertEqual(controls["midtone_contrast"].minimum, -30)
        self.assertEqual(controls["midtone_contrast"].maximum, 30)
        self.assertEqual(NUMBER_CONTROL_SPECS["midtone_contrast"]["minimum"], -30.0)
        self.assertEqual(NUMBER_CONTROL_SPECS["midtone_contrast"]["maximum"], 30.0)
        self.assertEqual(NUMBER_CONTROL_SPECS["midtone_contrast"]["api_key"], "pop")
        self.assertEqual(NUMBER_CONTROL_SPECS["midtone_contrast"]["api_scale"], 100.0)
        self.assertEqual(NUMBER_CONTROL_SPECS["midtone_contrast"]["step"], 2.0)
        self.assertEqual(controls["highlight_brightness"].value, 20)
        self.assertEqual(controls["highlight_dimming"].value, 80)
        self.assertEqual(controls["white_hot"].value, 60)
        self.assertEqual(controls["clip_guard"].value, 65)
        self.assertEqual(controls["shadow_depth"].value, 18)
        self.assertEqual(controls["shadow_depth"].minimum, 0)
        self.assertEqual(controls["shadow_depth"].maximum, 50)
        self.assertEqual(NUMBER_CONTROL_SPECS["shadow_depth"]["api_scale"], 100.0)
        self.assertEqual(NUMBER_CONTROL_SPECS["shadow_depth"]["adjustment_direction"], -1)
        self.assertEqual(controls["shadow_detail"].value, 2.1)
        self.assertEqual(controls["deep_lift"].value, 0.7)
        self.assertEqual(controls["black_floor_limit"].value, 0.1)
        self.assertEqual(controls["black_floor_speed"].value, 2.0)
        self.assertEqual(controls["clip_guard"].maximum, 200)

    def test_omits_individually_invalid_controls(self):
        response = {
            "params": {"bright_adj": 0, "hl_lift": float("nan")},
            "limits": {"bright_adj": [-5, 5], "hl_lift": [0, 0.4]},
        }
        controls = parse_number_controls(response)
        self.assertEqual(set(controls), {"brightness"})

    def test_requires_status_objects(self):
        with self.assertRaises(ValueError):
            parse_number_controls({"params": {}, "limits": []})


if __name__ == "__main__":
    unittest.main()
