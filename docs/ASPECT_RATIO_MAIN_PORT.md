# Aspect Ratio Select — Main-Branch Port Plan

**Status:** Inspection complete; implementation not started  
**Working branch:** `feature/aspect-ratio-select-main-port`  
**Authoritative baseline:** `main` at `6a0ddaa8301c0b15eabd28764526037d1f38386c`  
**Repository:** https://github.com/joemacjr92/uc-intg-tesseract

## Objective

Port only the Tesseract Aspect Ratio Select feature from `dev/framework-bootstrap` onto a branch created directly from `main`. The development branch is reference material, not a merge/rebase source or replacement baseline.

The feature selects the Tesseract `params.aspect_force` setting. It must not change `aspect_mode` or the runtime `aspect` value.

## Branch verification

- `main` and `feature/aspect-ratio-select-main-port` were compared on GitHub.
- Both point to `6a0ddaa8301c0b15eabd28764526037d1f38386c`; comparison status was `identical`, 0 commits ahead/behind, and 0 changed files.
- The working branch therefore begins as an exact copy of `main`.
- `dev/framework-bootstrap` is substantially divergent from `main` (125 commits ahead and 50 behind in the GitHub compare result). Do not merge, rebase, cherry-pick wholesale, or copy whole files from it.

## Aspect Ratio API contract

Read the selected setting from `GET /api/status` at `params.aspect_force`.

Write only the selected setting using `POST /api/params` with a body containing exactly `aspect_force`.

| Remote option | API value |
|---|---:|
| Auto | 0 |
| 1.78 | 1.78 |
| 1.85 | 1.85 |
| 2.00 | 2.0 |
| 2.20 | 2.2 |
| 2.39 | 2.39 |
| 2.76 | 2.76 |

Use this fixed option list for the initial port. No dynamic discovery of available values has been established.

The development parser treats missing, non-numeric, Boolean, and non-finite `aspect_force` values as unknown. The selector should display an empty current option for an unknown/unrecognized value rather than guessing.

## Main-branch behavior that must be preserved

- `intg_tesseract/number_specs.py` on `main` defines 18 Number controls. Keep all 18 definitions unchanged.
- Preserve `main`'s Number API scaling, validation, rounding, absolute-value handling, and adjustment behavior.
- In particular, do not copy development-branch Number changes into `device.py`. The development version changes Number validation/scaling and the increment/decrement target calculation.
- Preserve the current 2-second event polling, 30-second signal refresh, and 60-second status refresh.
- Preserve existing profile-selector code and behavior. Do not register or expose profile selection as part of this task.
- Preserve sensors, signal parsing, setup, API client, packaging, Docker, workflows, version metadata, and release configuration.

## Minimal implementation map

| File | Intended change |
|---|---|
| `intg_tesseract/aspect_ratio.py` | New module containing the seven fixed labels/API values, safe `params.aspect_force` parser, and numeric-value-to-label mapping. |
| `intg_tesseract/device.py` | Add aspect-ratio state/property; obtain it from the same existing `GET /api/status` request used for Number controls; add a validated setter that posts only `aspect_force`; clear state on disconnect. |
| `intg_tesseract/selector.py` | Add `TesseractAspectRatioSelect` and its factory alongside the existing profile selector. Do not alter the profile selector. |
| `intg_tesseract/driver.py` | Register only the new Aspect Ratio Select factory in the entity list; retain current sensors and Number entities. |
| `tests/test_aspect_ratio.py` | New focused parser and option-mapping tests. |
| `tests/test_device.py` | Add focused tests for status refresh, single-key API write, unsupported values, API rejection, and state preservation. Keep all existing tests. |
| `tests/test_selector.py` | Add focused tests for entity creation, option/current-value sync, unknown values, invalid options, and command-to-API mapping. Keep profile tests. |
| `README.md` | After implementation is complete, add an Aspect Ratio Select feature description and update the entity inventory/setup/usage wording without rewriting or removing existing documentation. |

## Device integration strategy

The current `main` implementation has `_load_number_controls()`, which fetches `/api/status` and returns only parsed Number controls. Its two callers are the regular Number-control refresh path and `adjust_number_value()`.

Prefer introducing a small status loader returning both the existing Number-control mapping and parsed aspect ratio, then update those two call sites. This avoids an additional status request and preserves the existing refresh cadence.

When adapting `adjust_number_value()`, retain the exact `main` Number adjustment calculation, including its `adjustment_direction` handling. Only additionally refresh/publish the aspect-ratio snapshot from that same response.

The aspect-ratio setter must:
1. Require a connected device.
2. Reject Booleans, non-numeric/non-finite values, and values outside the seven supported API values.
3. POST exactly `{"aspect_force": <selected numeric value>}` to `/api/params`.
4. Treat transport errors and an API response with `ok: false` as failure.
5. Leave the previous aspect-ratio state unchanged on failure.
6. Update local state, schedule the next normal status refresh, and publish an entity update only after success.

Do not change the Number setter's existing validation or step semantics while adding this method.

## Validation plan

Run the complete existing test suite plus the new focused tests. Run Ruff/lint checks using the repository's configured tooling. Do not report a test or lint result unless it has actually been run.

Review the final branch diff against `main`, not against `dev/framework-bootstrap`. Confirm:
- Only the files listed in the implementation map changed.
- No unrelated hunks are present in `device.py`, `selector.py`, `driver.py`, tests, or README.
- `number_specs.py` is unchanged and all 18 Number controls remain.
- Existing profile selector behavior remains unchanged and is not newly registered.
- No version, release, Docker, workflow, setup, sensor, or signal behavior changed.

No merge to `main`, release, tag, or PR action is authorized by this plan alone.

## Inspection findings and references

- Main device implementation: https://github.com/joemacjr92/uc-intg-tesseract/blob/main/intg_tesseract/device.py
- Development aspect parser: https://github.com/joemacjr92/uc-intg-tesseract/blob/dev/framework-bootstrap/intg_tesseract/aspect_ratio.py
- Development aspect selector reference: https://github.com/joemacjr92/uc-intg-tesseract/blob/dev/framework-bootstrap/intg_tesseract/selector.py
- Development focused parser tests: https://github.com/joemacjr92/uc-intg-tesseract/blob/dev/framework-bootstrap/tests/test_aspect_ratio.py
- Working branch: https://github.com/joemacjr92/uc-intg-tesseract/tree/feature/aspect-ratio-select-main-port

This document records the reviewed port strategy. It does not claim that the feature has been implemented or tested on the main-based branch.
