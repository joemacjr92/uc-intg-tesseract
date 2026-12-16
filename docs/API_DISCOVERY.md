# Live Tesseract API discovery

**Device tested:** `Joseph's Fire TV Cube`  
**Address:** `10.0.0.21:8090`  
**Capture date:** 2026-12-04  
**Access:** plain HTTP, no authentication  
**Scope:** read-only discovery. No POST requests or device-setting changes were made.

This document records observations from the live device. It complements, but does not replace, the supplied [API reference](../API.md). The API reference describes supported operations and semantics; this document records the actual responses seen on this device. A captured value is not automatically a proposed Unfolded Circle entity or control.

## 1. Discovery summary

The following endpoints have been queried:

| Endpoint | Result | Notes |
|---|---|---|
| `GET /api/name` | Captured | Device name |
| `GET /api/info` | Captured | Input and output signal details |
| `GET /api/status` | Captured | Top-level shape, runtime values, `params`, `limits`, and `defaults` |
| `GET /api/hdmi` | Captured | HDMI input status |
| `GET /api/events?since=0` | Captured | Event envelope, current state, sample events |
| `GET /api/health` | Captured | Historical problem records |
| `GET /api/presets` | Captured | Empty preset collection |
| `GET /api/dtm-presets` | Captured live | Three numbered DTM preset slots |
| `GET /api/preset?dtm=1\|2\|3` | Accepted live | Each DTM slot recall returned `ok=true` while idle |
| `GET /api/profiles` | Captured | Current profile kind and mappings |
| `GET /api/scenes` | Captured | Saved scenes and execution fields |
| `GET /api/scenes?apps=1` | Captured | App package identifiers |
| `GET /api/rules` | Captured | Empty rules collection and current state |
| `GET /api/cec` | Partially inspected | Main sections and representative values recorded; further CEC investigation deferred |

The supplied API reference remains the source for endpoint methods and documented write contracts. This discovery pass was intentionally read-only.

## 2. Device identity

`GET /api/name` returned:

```json
{"name":"Joseph's Fire TV Cube"}
```

The device was reached at `http://10.0.0.21:8090`.

## 3. Signal information: `GET /api/info`

At the time of capture, the device reported:

### Input

| Field | Value |
|---|---|
| Resolution | 1280 × 720 |
| Frame rate | 59.963 fps |
| Codec | H.264 |
| Decoder | `ammvdec_h264-00` |
| HDR | SDR |
| Colour | BT.709 |
| Gamut | BT.709 |

The last-source information identified app package `com.xfinity.cloudtvr.tenfoot`, SDR, 59.963 fps, with `ago_s=0`.

### Output

| Field | Value |
|---|---|
| Resolution | 3840 × 2160 |
| Refresh rate | 59.940 Hz |
| VIC | 97 |
| TMDS | 593.41 MHz |
| Mode | `2160p60hz` |
| Format | `422,12bit` |
| Signal | SDR |
| Colour | BT.2020 |
| Gamut | BT.709 |
| Label | BT.2020 |

Additional output fields included `pq_sink=1`. HDCP reported mode 22, authenticated 1, picture and sound mute flags 0, `failed=0`, `stuck=0`, and `restarted=0`. The output control fields reported mode `2160p60hz`, attribute `422,12bit`, and empty rate/guard/bandwidth notes.

The captured input was 720p SDR while the output was 4K SDR. The API's map string appeared as `BT.709 â BT.2020` in the pasted PowerShell output; this may be an encoding/display issue and must not be used as a parsed semantic value without verification.

Other observations: `playing=true`, `md_frames=1`, upgrade off, geometry off, audio input/output null, and HDMI type `L-PCM`.

**Integration relevance:** this endpoint contains useful source and output signal information. Input and output must remain separate concepts; the values above demonstrate that they can differ substantially.

## 4. Runtime and configuration: `GET /api/status`

### Top-level response shape

The captured top-level keys were:

```text
dble_drop, dble_pixels, frame, fps, dtm, last, raw_peak, curve_peak,
change, fall, avg_hl, scene_target, target_raw, cuts, black_floor,
handshake, cal_set, aspect, bar_v, bar_h, subs, subs_keep_t, subs_keep_b,
peak, params, limits, defaults, protected, osd, osd_wanted, hist, curve,
history
```

The `dtm` object contains `active`, `idle_s`, and `reason`.

### Runtime values at capture time

| Field | Value |
|---|---:|
| `dble_drop` | 0.00 |
| `dble_pixels` | 0 |
| `frame` | 0 |
| `fps` | 0.00 |
| `dtm.active` | false |
| `dtm.idle_s` | -1.0 |
| `dtm.reason` | `no HDR10 video yet` |
| `last.raw_peak` | 0.0 |
| `last.curve_peak` | 0.0 |
| `last.fall` | 0.00 |
| `last.avg_hl` | 0.0 |
| `last.scene_target` | 0.0 |
| `last.target_raw` | 0.0 |
| Current `raw_peak`, `curve_peak`, `change`, `fall`, `avg_hl`, `scene_target`, `target_raw` | null |
| `cuts` | 0 |
| `black_floor.floor` | 92.3291 |
| `black_floor.off` | 0.0000 |
| `black_floor.watched` | 0 |
| `handshake.ms` | 1806 |
| `handshake.n` | 2 |
| `handshake.netflix` | 0 |
| `handshake.trim` | 0 |
| `cal_set` | `sdr` |
| `aspect` | 1.778 |
| `bar_v`, `bar_h` | 0.0000 |
| `peak.nits` | 2600 |
| `peak.key` | `target_nits` |

The live tone-mapping values were idle because the current source was SDR. The `last` object and current fields are distinct: current values can be null while `last` retains the previous sample. The integration must preserve this distinction rather than replacing null current values with historical values.

### Current parameter values

The complete `params` object was captured. The values below are the values returned by this device at that time, not recommended settings:

```json
{
  "target_nits": 2600, "target_nits_hdr": 2000, "peak_percentile": 0.99999,
  "dble_strength": 0, "dble_low": 65, "dble_high": 95, "dble_area": 30000,
  "dble_contrast": 35, "dble_readout": 0, "subs_ignore": 1, "subs_band": 18,
  "rise_seconds": 0.25, "fall_seconds": 2, "cut_threshold": 0.6,
  "cut_rolling": 1, "steady": 0, "steady_peak": 1, "clip_nits": 4000,
  "chroma_out": 1, "kodi_upgrade": 0, "kodi_deband": 0, "kodi_sharp": 0,
  "kodi_up4k": 0, "kodi_up4k_chroma": 1, "dyn_tuning": 0.5,
  "avghl_ceiling": 2.05542, "punch": 4, "curve": 1, "add_peak": 0,
  "min_ratio": 1.08377, "floor_exp": 0.36, "fall_hl_mod": 0.8,
  "shadow_depth": 0.183, "hl_lift": 0.2, "hl_desat": 0.2032,
  "ahead_frames": 2, "hdmi_ahead": 1, "aspect_mode": 0, "aspect_scope": 240,
  "menu_scope": 0, "aspect_subs": 1, "chroma_up": 1, "scale_up": 3,
  "scale_v": 1, "scale_down": 0, "aspect_lens": 133, "aspect_nls": 0,
  "aspect_min": 0, "aspect_force": 0, "mask_top": 0, "mask_bottom": 0,
  "mask_left": 0, "mask_right": 0, "cust_top": 0, "cust_bottom": 0,
  "cust_left": 0, "cust_right": 0, "out_format": 0, "out_format_4k60": 0,
  "out_bandwidth": 0, "out_depth": 0, "out_res": 0, "out_res_revealed": 0,
  "in_res": 1, "out_rate": 0, "edid_mode": 1, "edid_res": 0,
  "edid_rates": 0, "edid_hdr": 2, "edid_peak": 0, "edid_black": 0,
  "edid_420": 0, "edid_depth": 0, "edid_allm": 0, "edid_extra": 0,
  "apps_dv": 2, "kodi_dv": 1, "cec_switch": 0, "hw_ahead": 1,
  "asp_precise": 0, "out_range": 0, "black_auto": 1, "black_auto_nits": 0.1,
  "black_auto_s": 2, "dtm_static": 0, "power_all": 0, "vol_cec": 0,
  "ww_pause": 1, "vol_rate": 120, "vol_step": 1, "vol_delay": 0,
  "pair_prompt": 0, "hdmi_wake": 0, "rate_stay": 1, "obj_view": 1,
  "net_hold": 0, "net_hold_adj": 0, "net_strict": 0, "cal_black": 0,
  "cal_white": 100, "cal_gamma": 0, "cal_r_gain": 100, "cal_g_gain": 100,
  "cal_b_gain": 100, "cal_r_off": 0, "cal_g_off": 0, "cal_b_off": 0,
  "calh_black": 0, "calh_white": 100, "calh_gamma": 0, "calh_r_gain": 100,
  "calh_g_gain": 100, "calh_b_gain": 100, "calh_r_off": 0,
  "calh_g_off": 0, "calh_b_off": 0, "lldv_dst": 2, "out_gamut": 0,
  "out_hdr": 2, "out_black": 0.005, "out_gamma": 0, "osd_nits": 203,
  "gamut_limit": 0, "prim_rx": 0.68, "prim_ry": 0.32, "prim_gx": 0.265,
  "prim_gy": 0.69, "prim_bx": 0.15, "prim_by": 0.06, "edid_dv": 0,
  "edid_dv_max": 2000, "edid_dv_min": 0.001, "edid_dv_prim": 0,
  "out_hdcp": 0, "hdcp_keeper": 1, "hdcp_retry": 10, "hdmi_444": 1,
  "sig_hdmi": 0, "sig_apps": 0, "low_latency": 2, "genlock": 1,
  "lip_sync": 1, "clip_guard": 0.65, "blue_weight": 0.08,
  "red_weight": 0.36, "green_weight": 0.59, "gain_mix": 1,
  "white_fit": 0.2297, "top_shape": 0.7, "deep_lift": 0.7, "pop": 0,
  "shadow_sep": 0, "keep_dim": 2.3, "oetf_room": 0.56, "split_room": 0.33,
  "white_top": 0.966, "white_log": 1, "white_dim": 0.25, "white_sat": 1.8,
  "cg_share": 0.748, "cg_top0": 0.86, "cg_topmax": 0.616, "cg_knee": 0.9,
  "split_share": 0.55, "split_knee": 0.4, "split_capmode": 1,
  "flat_exp": 0.75, "flat_share": 0.002, "bright_adj": 0, "punch_adj": 0,
  "scene_bright": 0, "avg_lum": 0.5, "white_hot": 0.6, "colour_adj": 0,
  "depth_adj": 2.5, "hl_adj": 0, "shadow_adj": 0, "shadow_keep": 2.06663,
  "contrast": 0, "contrast_no_darken": 1, "flicker_ms": 250,
  "speed_scale": 1.516, "speed1": 10, "speed2": 20, "speed3": 40,
  "speed4": 80, "speed5": 160, "speed6": 320, "geo_on": 0,
  "geo_filter": 0, "geo_kv": 0, "geo_kh": 0, "geo_pin": 0, "geo_curve": 0,
  "geo_c0x": 0, "geo_c0y": 0, "geo_c1x": 0, "geo_c1y": 0,
  "geo_c2x": 0, "geo_c2y": 0, "geo_c3x": 0, "geo_c3y": 0,
  "geo_grid": 0, "geo_pt": 0, "geo_px": 0, "geo_py": 0
}
```

### Limits and defaults

The full `limits` object was captured in a separate 828-line PowerShell text capture. Its structure supplies numeric lower and upper bounds for settings. The full `defaults` object was also captured.

Important ranges include:

| Setting | Minimum | Maximum |
|---|---:|---:|
| `target_nits`, `target_nits_hdr` | 20 | 10000 |
| `peak_percentile` | 0.99 | 1 |
| `dble_strength` | 0 | 100 |
| `dble_low` | 35 | 90 |
| `dble_high` | 65 | 100 |
| `dble_area` | 1000 | 800000 |
| `dble_contrast` | 0 | 80 |
| `rise_seconds` | 0 | 10 |
| `fall_seconds` | 0 | 30 |
| `cut_threshold` | 0.05 | 2 |
| `clip_nits` | 0 | 10000 |
| `dyn_tuning` | 0 | 100 |
| `punch` | 0 | 10 |
| `aspect_mode` | 0 | 6 |
| `aspect_scope` | 200 | 280 |
| `scale_up` | 0 | 4 |
| `aspect_lens` | 100 | 200 |
| `out_format`, `out_format_4k60` | 0 | 5 |
| `out_bandwidth` | 0 | 18 |
| `out_depth` | 0 | 12 |
| `out_res` | 0 | 6 |
| `out_rate` | 0 | 120 |
| `black_auto_nits` | 0.02 | 0.3 |
| `black_auto_s` | 0.25 | 8 |
| `vol_rate` | 80 | 400 |
| `vol_step` | 1 | 3 |
| `vol_delay` | 0 | 600 |
| `cal_black`, `calh_black` | -20 | 20 |
| `cal_white`, `calh_white` | 80 | 120 |
| `cal_gamma`, `calh_gamma` | -0.5 | 0.5 |
| `out_gamut`, `out_hdr` | 0 | 2 |
| `out_black` | 0 | 1 |
| `out_gamma` | 0 | 2.6 |
| `osd_nits` | 80 | 1000 |
| `edid_dv_max` | 100 | 10000 |
| `edid_dv_min` | 0 | 1 |
| `hdcp_retry` | 5 | 120 |
| `low_latency` | 0 | 2 |
| `clip_guard` | 0 | 2 |
| `deep_lift` | -1 | 1.4 |
| `pop` | -0.3 | 0.3 |
| `shadow_keep` | 0 | 50 |
| `flicker_ms` | 0 | 5000 |
| `speed_scale` | 0.1 | 5 |
| `geo_grid` | 0 | 17 |
| `geo_pt` | 0 | 288 |

The captured limits cover the following parameter groups. Ranges are inclusive as returned by the device. This table records the full set of ranges extracted from the live `limits` response; it does not assign labels or meanings to enum values.

| Setting(s) | Minimum | Maximum |
|---|---:|---:|
| `target_nits`, `target_nits_hdr` | 20 | 10000 |
| `peak_percentile` | 0.99 | 1 |
| `dble_strength` | 0 | 100 |
| `dble_low` | 35 | 90 |
| `dble_high` | 65 | 100 |
| `dble_area` | 1000 | 800000 |
| `dble_contrast` | 0 | 80 |
| `dble_readout`, `subs_ignore`, `cut_rolling`, `steady_peak`, `chroma_out`, `kodi_upgrade`, `kodi_up4k_chroma`, `curve`, `add_peak`, `menu_scope`, `aspect_subs`, `chroma_up`, `scale_v`, `aspect_nls`, `edid_black`, `edid_420`, `edid_allm`, `kodi_dv`, `hw_ahead`, `asp_precise`, `out_range`, `black_auto`, `dtm_static`, `vol_cec`, `ww_pause`, `pair_prompt`, `hdmi_wake`, `rate_stay`, `obj_view`, `hdcp_keeper`, `hdmi_444`, `genlock`, `lip_sync`, `gain_mix`, `white_log`, `white_dim`, `split_capmode`, `contrast_no_darken`, `geo_on` | 0 | 1 |
| `subs_band` | 5 | 30 |
| `rise_seconds` | 0 | 10 |
| `fall_seconds` | 0 | 30 |
| `cut_threshold` | 0.05 | 2 |
| `steady` | 0 | 0 |
| `clip_nits` | 0 | 10000 |
| `kodi_deband` | 0 | 2 |
| `kodi_sharp` | 0 | 3 |
| `kodi_up4k` | 0 | 2 |
| `dyn_tuning` | 0 | 100 |
| `avghl_ceiling` | 0 | 6 |
| `punch` | 0 | 10 |
| `min_ratio` | 1 | 4 |
| `floor_exp` | 0 | 1 |
| `fall_hl_mod` | 0 | 1 |
| `shadow_depth` | 0 | 0.5 |
| `hl_lift` | 0 | 0.4 |
| `hl_desat` | 0 | 2 |
| `ahead_frames` | 0 | 2 |
| `hdmi_ahead` | 0 | 2 |
| `aspect_mode` | 0 | 6 |
| `aspect_scope` | 200 | 280 |
| `aspect_subs` | 0 | 1 |
| `scale_up` | 0 | 4 |
| `scale_down` | 0 | 2 |
| `aspect_lens` | 100 | 200 |
| `aspect_min`, `aspect_force` | 0 | 3 |
| `mask_top`, `mask_bottom`, `mask_left`, `mask_right` | 0 | 30 |
| `cust_top`, `cust_bottom`, `cust_left`, `cust_right` | 0 | 45 |
| `out_format`, `out_format_4k60` | 0 | 5 |
| `out_bandwidth` | 0 | 18 |
| `out_depth` | 0 | 12 |
| `out_res` | 0 | 6 |
| `out_res_revealed` | 0 | 15 |
| `in_res`, `edid_mode` | 0 | 1 |
| `out_rate` | 0 | 120 |
| `edid_res`, `edid_rates`, `edid_hdr` | 0 | 2 |
| `edid_peak` | 0 | 10000 |
| `edid_depth` | 0 | 12 |
| `edid_extra` | 0 | 3 |
| `apps_dv` | 0 | 3 |
| `cec_switch` | 0 | 1 |
| `black_auto_nits` | 0.02 | 0.3 |
| `black_auto_s` | 0.25 | 8 |
| `power_all` | 0 | 2 |
| `vol_rate` | 80 | 400 |
| `vol_step` | 1 | 3 |
| `vol_delay` | 0 | 600 |
| `net_hold` | 0 | 10 |
| `net_hold_adj` | -2 | 2 |
| `net_strict` | 0 | 2 |
| `cal_black`, `calh_black` | -20 | 20 |
| `cal_white`, `calh_white`, all SDR/HDR RGB gains | 80 | 120 |
| `cal_gamma`, `calh_gamma` | -0.5 | 0.5 |
| all SDR/HDR RGB offsets | -20 | 20 |
| `lldv_dst` | 1 | 2 |
| `out_gamut`, `out_hdr` | 0 | 2 |
| `out_black` | 0 | 1 |
| `out_gamma` | 0 | 2.6 |
| `osd_nits` | 80 | 1000 |
| `gamut_limit` | 0 | 3 |
| `prim_rx` | 0.4 | 0.8 |
| `prim_ry` | 0.2 | 0.45 |
| `prim_gx` | 0.05 | 0.4 |
| `prim_gy` | 0.45 | 0.9 |
| `prim_bx` | 0.1 | 0.2 |
| `prim_by` | 0.01 | 0.15 |
| `edid_dv` | 0 | 2 |
| `edid_dv_max` | 100 | 10000 |
| `edid_dv_min` | 0 | 1 |
| `edid_dv_prim` | 0 | 2 |
| `out_hdcp` | 0 | 2 |
| `hdcp_retry` | 5 | 120 |
| `sig_hdmi`, `sig_apps` | 0 | 3 |
| `low_latency` | 0 | 2 |
| `clip_guard` | 0 | 2 |
| `blue_weight`, `red_weight`, `green_weight` | 0.0625 | 1 |
| `white_fit` | 0 | 0.5 |
| `top_shape` | 0 | 1 |
| `deep_lift` | -1 | 1.4 |
| `pop` | -0.3 | 0.3 |
| `shadow_sep` | 0 | 1 |
| `keep_dim` | 0 | 3 |
| `oetf_room` | 0 | 0.6 |
| `split_room` | 0 | 0.5 |
| `white_top` | 0.9 | 1 |
| `white_sat` | 0 | 2 |
| `cg_share` | 0 | 1.5 |
| `cg_top0`, `cg_knee` | 0.5 | 1 |
| `cg_topmax` | 0 | 1 |
| `split_share` | 0 | 1 |
| `split_knee` | 0.05 | 1 |
| `flat_exp` | 0 | 1 |
| `flat_share` | 0.002 | 0.1 |
| `bright_adj`, `punch_adj`, `colour_adj`, `hl_adj`, `shadow_adj` | -5 | 5 |
| `scene_bright` | -1 | 1 |
| `avg_lum`, `white_hot`, `contrast` | 0 | 1 |
| `depth_adj` | 0 | 5 |
| `shadow_keep` | 0 | 50 |
| `flicker_ms` | 0 | 5000 |
| `speed_scale` | 0.1 | 5 |
| `speed1` through `speed6` | 0 | 1000 |
| `geo_filter` | 0 | 3 |
| `geo_kv`, `geo_kh`, `geo_c0x`, `geo_c0y`, `geo_c1x`, `geo_c1y`, `geo_c2x`, `geo_c2y`, `geo_c3x`, `geo_c3y` | -25 | 25 |
| `geo_pin`, `geo_curve` | -15 | 15 |
| `geo_grid` | 0 | 17 |
| `geo_pt` | 0 | 288 |
| `geo_px`, `geo_py` | -20 | 20 |

Some of the settings share the same numeric range but are distinct API keys. The raw `limits` response remains the exact reference for implementation and should be re-captured if the device firmware changes. For binary/range groups, the table groups keys to keep the document readable; consult the response before generating entity definitions.

The defaults are a separate map and must not be substituted for current `params`. Notable current/default differences included:

| Setting | Current | Default |
|---|---:|---:|
| `target_nits` | 2600 | 100 |
| `target_nits_hdr` | 2000 | 0 |
| `in_res` | 1 | 0 |
| `edid_mode` | 1 | 0 |
| `edid_hdr` | 2 | 0 |
| `apps_dv` | 2 | 0 |
| `black_auto` | 1 | 0 |
| `out_hdr` | 2 | 0 |
| `edid_dv_max` | 2000 | 1000 |
| `edid_dv_min` | 0.001 | 0.005 |
| `speed_scale` | 1.516 | 1 |

Do not infer enum labels or meanings from numeric limits alone. For settings whose limits are integer ranges, valid values may represent enumerated choices rather than a continuous slider.

### Aspect-ratio override follow-up (2026-12-15)

A follow-up comparison of three `GET /api/status` captures was made while changing the Tesseract OSD's aspect-ratio selection:

| OSD selection | `params.aspect_force` |
|---|---:|
| Auto | 0 |
| 2.20:1 | 2.2 |
| 2.39:1 | 2.39 |

In the 2.39:1 capture, `params.aspect_mode` remained `0`, and the top-level runtime `aspect` remained `1.778`. This supports treating `aspect_force` as the selected OSD aspect-ratio override, distinct from the runtime-detected picture shape and `aspect_mode`.

The user reports the fixed OSD choices are Auto, 1.78:1, 1.85:1, 2.00:1, 2.20:1, 2.39:1, and 2.76:1. The live `limits.aspect_force` range is `[0, 3]`; this range does not enumerate the valid choices. Dynamic option discovery has not been established, so the initial UC Select uses the user-confirmed fixed list.

## 5. HDMI input: `GET /api/hdmi`

The captured response reported the HDMI input as inactive:

| Field | Value |
|---|---|
| `app` | `com.xfinity.cloudtvr.tenfoot` |
| `on` | 0 |
| `decoding` | 0 |
| `stable` | 0 |
| `width`, `height` | 0 |
| `fps` | 0.00 |
| `color` | `0-RGB` |
| `bits` | 0 |
| `hdr` | empty |
| `allm` | 0 |
| `timing`, `lock` | empty |
| `lip_sync` | 1 |
| `lag_us`, `frame_us` | 0 |
| `source_5v`, `tmds`, `recovered` | 0 |
| `recover_why` | empty |
| `hdr_flips` | 0 |
| `curves_own`, `curves_late` | -1 |
| `ahead` | 0 |

The nested `hdcp` object reported empty `ver`, `state=0`, `ok=0`, `restarts_30s=0`, and `error=0`.

This is consistent with the tested Fire TV Cube using an internal application rather than the Tesseract's external HDMI input. Preserve inactive/unknown values as reported; do not turn them into active signal measurements.

## 6. Events: `GET /api/events?since=0`

The event response envelope contains:

- `last`: latest event ID
- `state`: consolidated state snapshot
- `events`: ordered event records

The captured response had `last=59`. The API reference documents retention of the latest 64 events and the incremental cursor contract: start with `since=0`, then use the returned `last` as the next cursor.

A sample event contained `id`, `time`, `cube`, `type`, `value`, `was`, and a nested `state`. Sample types included `paused`, `source`, and `output`.

The sample state included:

```json
{
  "source": "org.xbmc.kodi.fel",
  "playing": "yes",
  "hdr": "Dolby Vision",
  "output": "2160p24hz 444,8bit",
  "aspect": "1.78",
  "dtm": "off",
  "res": "2160p",
  "fps": "23.976",
  "allm": "no",
  "paused": "yes",
  "watching": "yes"
}
```

Another sample event showed a source transition from `org.xbmc.kodi.fel` to `com.brokenlight.cubevp.launcher`; an output event showed a change from `2160p24hz 444,8bit` to `2160p60hz 444,8bit`.

**Implementation implications:**

1. Acquire a full initial state and the current event cursor.
2. Poll incrementally using the last acknowledged event ID.
3. Process events in order and update only affected state.
4. Handle the 64-event retention limit and detect gaps after disconnection.
5. Perform a full refresh during initialization and after recovery/gap detection.
6. Do not assume the sample event types are the complete event vocabulary.
7. Treat the nested event state as a useful consolidated snapshot, not as proof that every event type has been observed.

The API documentation says a device handles one request at a time and recommends polling only a few times per second at most. The integration should use a conservative interval and serialize requests.

## 7. Health: `GET /api/health`

The capture contained two historical problem records:

| Kind | Text |
|---|---|
| `rollback` | The new version kept stopping, so the one before it was put back. |
| `crash` | It stopped and started again by itself. |

Each record contains `kind`, `id`, `t` (Unix timestamp), and `text`.

These are historical problem notifications, not proof that the device is currently unhealthy. The API reference documents kinds including `update`, `rollback`, `crash`, and `panic`, and says only the latest of each is retained. A future diagnostic entity must preserve this historical meaning.

## 8. Presets and profiles

### `GET /api/presets`

Returned:

```json
{"presets":[]}
```

There were no saved presets at capture time. The integration should support an empty collection and should not show a preset selector when there are no selectable presets.

### `GET /api/profiles`

Returned:

```json
{
  "kind": "sdr",
  "map": {
    "game": "",
    "hdmi": "",
    "film": "",
    "video": "",
    "sdr": ""
  }
}
```

The current kind was `sdr`; all five mappings were empty. The API reference describes these as preset mappings by content category. The exact lifecycle for creating profiles/presets is not part of this read-only capture.

## 9. Scenes and app list

### `GET /api/scenes`

Returned:

```json
{
  "saved": false,
  "scenes": [
    {"name": "Movie night", "steps": "cube=wake;cec=on;open=home"},
    {"name": "Off", "steps": "cec=off"}
  ],
  "running": null,
  "last": null
}
```

The two returned scenes match the documented initial scenes. `running` and `last` were null. The API reference explains that scenes are ordered steps and can be run by the control page, app widgets, or automations. No scene was executed during discovery.

### `GET /api/scenes?apps=1`

Returned app package identifiers:

```text
com.brokenlight.cubevp.launcher
com.peacock.peacockfiretv
com.amazon.firebat
com.amazon.firetv.troubleshooting
com.amazon.spiderpork
com.amazon.whasettings
com.brokenlight.cubevp
com.prome3us.commandcraft
org.xbmc.kodi.fel
```

This response is an app list, not an additional scene list. The API reference describes these as app packages that a scene can open.

## 10. Rules: `GET /api/rules`

The response contained:

- `pause=30`
- `rules=[]`
- `state`: current consolidated playback state

The captured state was:

```json
{
  "source": "com.amazon.firebat",
  "playing": "no",
  "hdr": "none",
  "output": "2160p60hz 422,12bit",
  "aspect": "1.78",
  "dtm": "off",
  "res": "none",
  "fps": "0.000",
  "allm": "no",
  "paused": "no",
  "watching": "no"
}
```

The API reference documents `pause` as the number of seconds a pause still counts as watching (default 30). No rules were configured. The returned state differed from earlier `/api/events` samples, confirming that these are time-dependent snapshots.

Rules can run actions including profile changes, webhooks, CEC, IR, lens memories, and scenes. Their write and execution behavior has not been tested in this discovery pass.

## 11. CEC: discovered, deferred

CEC was inspected far enough to understand the broad response structure, but it is not a current integration priority. No CEC commands or settings were changed.

The response's top-level keys were:

```text
gen, own, scanning, age_s, devices, audio, active, routes, fireos, undo, log
```

Captured observations:

- `gen=1078`.
- Five devices were listed:
  - logical address 0: `OLED65G6WU`, Display, LG, vendor `00e091`, physical address `0.0.0.0`, CEC version 1.4.
  - logical address 3: `DRAGON`, Tuner, vendor `0c4b49`, physical address `2.0.0.0`.
  - logical address 4: unnamed Player, LG, vendor `00e091`, physical address `2.2.0.0`.
  - logical address 5: `DRAGON`, Audio system, vendor `0c4b49`, physical address `2.0.0.0`, CEC version 1.4.
  - logical address 11: `AM9 Pro`, Player, LG, vendor `00e091`, physical address `2.1.0.0`.
- Device records include `la`, `name`, `type`, `maker`, `vendor`, `pa`, `pa_known`, `power`, `ver`, `sam`, `seen_s`, `behind`, and `can`.
- The `can` map contains capability indicators for status, name, address, vendor, version, wake, standby, keys, volume, audio mode, and routing. Values 1, 0, and -1 must remain distinct; the API reference defines these as supported, unsupported/refused, and not yet tried.
- Audio reported `volume=-1`, `mute=false`, `db=null`, `to=5`.
- `active` was an empty string.
- `routes` included `standby=list`, `display_off=cube`, `vol=auto`, `play=none`, `play_wake=0`, `home_wake=1`, `switch_amp=0`, `remote_power=follow`, empty power lists, and an empty `src` object.
- `fireos` contained four comparisons: `cec`, `sleep_in`, `sleep_out`, and `otp`. Each reports `now`, `fire`, and `ours`; the values must not be conflated.
- The captured `log` included recent CEC device-appearance messages.
- `undo=true` was returned.

CEC details are deliberately not expanded into proposed integration entities or controls. The `own`, `scanning`, and `age_s` sections were not inspected individually. Revisit only if a later feature requires CEC state or control.

## 12. Integration implications and remaining discovery

### Findings that are useful now

1. **Playback and signal monitoring:** `/api/events` and `/api/info` are the strongest initial sources for source, playing, HDR, output mode, resolution, frame rate, aspect, DTM, ALLM, pause, and watching state.
2. **Tone-mapping telemetry:** `/api/status` exposes current and historical samples, target peak, black-floor information, counters, and configuration. Null/current versus last/historical semantics must be preserved.
3. **Configuration controls:** `params`, `limits`, and `defaults` provide the foundation for a future settings model, but numeric enum meanings still need labels/verification. Do not blindly expose every parameter as a UC number entity.
4. **HDMI input:** `/api/hdmi` provides diagnostics for the external HDMI path; its inactive values should not be mistaken for a connected signal.
5. **Diagnostics:** `/api/health` can support historical health reporting if useful.
6. **Presets, profiles, scenes, and rules:** these are available API concepts, but the live device currently has no saved presets, no profile mappings, and no rules. Two initial scenes are present.
7. **CEC:** defer.

### Remaining discovery work

- Capture `/api/info`, `/api/status`, and `/api/events` under HDR10 playback, Dolby Vision playback, paused playback, and no playback.
- Inspect the complete `state` object returned by `/api/events` in a readable format and record changes across source transitions.
- Verify event cursor behavior, retention/gap handling, and reconnect behavior against the device.
- Determine enum labels and semantics for any settings considered for control entities.
- Inspect other documented read endpoints only when they can inform an agreed first set of monitoring entities or controls (for example `/api/ir`, `/api/edid`, or calibration information). Avoid broad exploration of unrelated CEC, image-analysis, and backup endpoints.
- Before implementing writes, verify the exact command contract from the API reference and design state-convergence tests. No writes have been validated yet.

## 13. Safety and interpretation rules

- This discovery was read-only. Do not infer that a write operation is safe merely because it is documented.
- Keep `params`, `limits`, and `defaults` separate.
- Preserve null, empty string, zero, and negative sentinel values as distinct data.
- Preserve current and historical status fields separately.
- Treat observed values as one device snapshot, not universal defaults.
- Do not infer enum labels from numeric ranges.
- Keep CEC out of the first implementation scope unless a concrete use case makes it necessary.

## 14. Updated upstream API reference (2026-12-15)

The upstream Tesseract API reference supplied as `new.API.md` was promoted to the repository's canonical `API.md` on `tests-and-docs`. The duplicate staging file was removed after promotion. The newer reference documents additional API surfaces, including three DTM preset slots and their load route, direct aspect-ratio control, PJLink projector commands, Cube sleep/power controls, and lens-memory recall. It also expands HDMI/HDCP and preset/profile response details.

These additions are API documentation, not proof that the corresponding operations have been validated against the live processor. In particular, DTM preset loading, full-preset loading, and profile mapping writes require a successful live response and verified state convergence before implementation as Remote controls. The integration's current Aspect Ratio Select remains the established control; do not replace it solely because a newer direct endpoint is documented. Remote feature selection should prioritize high-value, low-clutter actions such as named DTM preset recall and avoid exposing calibration, waveform, histogram, or other fine-detail controls without a clear Remote use case.


## 15. Live DTM preset API acceptance (2026-12-15)

The physical API acceptance checks were completed against the active Tesseract at `10.0.0.16:8090`, from PC `10.0.0.20`. No video was playing during these requests.

- TCP port 8090 was reachable.
- `GET /api/status?lite=1` succeeded and reported `dtm.active=false` with `reason=no HDR10 video yet`.
- `GET /api/dtm-presets` returned HTTP 200 and:

  ```json
  {"slots":[{"slot":1,"name":"DTM 1"},{"slot":2,"name":"DTM 2"},{"slot":3,"name":"DTM 3"}]}
  ```

- `GET /api/preset?dtm=1`, `?dtm=2`, and `?dtm=3` each returned `ok=true`.

**Evidence boundary:** these results confirm reachability, slot discovery, and application-level acceptance of all three recall requests. They do not confirm that the expected DTM parameters converged or that HDR10 image processing changed. No before/after parameter comparison was performed. No save or delete operation was called.

The integration implementation uses `GET /api/dtm-presets` once during connection setup and the shared serialized client for `GET /api/preset?dtm=<slot>` when a button is pressed. See the [DTM preset buttons](REMOTE_FEATURE_REVIEW.md#9-dtm-button-implementation-status) and [development handoff](DEVELOPMENT_HANDOFF.md).


## 16. DTM integration acceptance and Remote scope update (2026-12-15)

The user has now confirmed the integration-level behavior:
- The three DTM button display names are the names returned by `GET /api/dtm-presets`.
- Pressing the buttons recalls/changes the corresponding preset on the Tesseract device.
- A preset name changed in the Tesseract UI is reflected after the integration is reloaded. Immediate refresh is not supported or required; this is accepted for now.
- No physical Remote or HDR10 processing validation is required for acceptance.

This closes the DTM integration feature. The earlier note that dynamic-name simulator validation and physical Remote validation were still outstanding is superseded by this user confirmation and the explicit decision not to perform physical Remote/HDR10 tests. This does not claim that HDR10 image processing was independently measured.

For further Remote feature ideas, see `docs/REMOTE_FEATURE_REVIEW.md` Section 10. PJLink picture blank/unblank is the leading candidate for a use-case discussion; full presets, profile mappings, scenes/app launching, CEC, Cube sleep, and IR management remain deferred. No additional feature is approved for implementation by this discovery update.


## 17. OSD visibility working contract (2026-12-16)

For the native OSD toggle work, the user has directed the integration to treat the top-level `osd` field returned by `GET /api/status?lite=1` as the current visibility indicator, with numeric `0` meaning OSD off. The implementation should interpret numeric `1` as OSD on.

This is an explicit user-approved working assumption for the integration feature; it is not a new physical-device capture or independent verification of firmware semantics. The implementation must read the field fresh on each button press, reject missing/invalid values without issuing a command, and then call `POST /api/osd?show=1` when off or `POST /api/osd?show=0` when on. Do not use `osd_wanted`, cached state, or `?tv=1` as the toggle source. See [Native OSD and navigation controls](NATIVE_OSD_CONTROLS.md).


## 18. Native OSD and navigation implementation (2026-12-16)

The user-approved native OSD/navigation feature is implemented in the runtime on `feature-validation` and mirrored byte-for-byte to `tests-and-docs`.

- Seven momentary Button entities are created by `create_native_buttons()`: OSD, Up, Down, Left, Right, Select, and Back.
- OSD reads a fresh `GET /api/status?lite=1` on every press. The top-level `osd` field is interpreted using the explicit user-approved working assumption: numeric 0 means off and numeric 1 means on. Missing, boolean, string, non-binary, or otherwise malformed values fail safely without a write.
- A dedicated device-level `asyncio.Lock` serializes the complete OSD read/decide/write operation, including concurrent button presses.
- OSD writes use `POST /api/osd?show=1|0`. Navigation writes use `POST /api/key?code=<fixed-code>` with Up 19, Down 20, Left 21, Right 22, Select 23, and Back 4.
- Device methods require a successful JSON mapping response with `ok=true`; transport errors, malformed responses, and explicit rejection return failure to the Button entity.
- No OSD sensor, Switch, separate Show/Hide buttons, arbitrary key-code control, or new polling task was added.

Unit tests are present in `tests/test_native_button.py` and `tests/test_native_controls_device.py`. GitHub Actions run #232 passed the compile check, all 104 unit tests, and Ruff. The preceding run #231 also passed compilation and all 104 tests but exposed one unused import; that lint issue was corrected before run #232. Simulator validation has not yet been performed. Physical Tesseract validation has not been performed. The `osd` semantics remain the user's accepted working assumption, not an independently verified firmware claim.
