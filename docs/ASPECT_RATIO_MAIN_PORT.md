# Aspect Ratio Select — Main-Branch Port Plan

**Status:** Aspect Ratio Select implementation and floating-point readback fix are in place; initial UC command-registration failure cleared after a clean restart; preparing the 0.2.0 release build  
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


## Physical validation report — 2026-12-15

### User-observed behavior on the main-based 0.2.0 branch

The entity is present in the Unfolded Circle Remote, but:

1. It does not initialize with the processor's current aspect-ratio value.
2. Selecting another option does not change the aspect-ratio value shown by the Tesseract Web UI.
3. The same feature worked on `dev/framework-bootstrap` before the isolated port.

This means the previous simulator/unit coverage was insufficient: it proved option-to-value mapping and mocked setter behavior, but did not prove the live `/api/status` value mapping or that the real processor accepts the write.

### Confirmed regression: exact floating-point matching

The development branch's `aspect_ratio_option()` maps numeric values with:

```python
math.isclose(float(value), api_value, rel_tol=0, abs_tol=1e-6)
```

The main-based port changed this to exact equality:

```python
number == api_value
```

That is an unjustified behavioral change from the known-working implementation. A status value with harmless floating-point representation noise (for example, `2.3900000001`) will map to an empty current option in the port, although the development branch maps it to `2.39`.

**Next corrective change:** restore the development branch's tolerant comparison in `aspect_ratio_option()`, retaining the port's input type, Boolean, and finite-number checks. Add tests for representative floating-point noise within tolerance and for values outside tolerance. Do not broaden the tolerance beyond the known-working `1e-6`.

### Write-path comparison: no confirmed code-level explanation yet

The development and main-based branches were compared for the Aspect Ratio path:

- Both selector command handlers accept `Commands.SELECT_OPTION`, map the selected label through `ASPECT_RATIO_VALUES`, and call `device.set_aspect_ratio()`.
- Both setters issue `POST /api/params` with only `{"aspect_force": <numeric value>}`.
- Both use the same `TesseractApiClient.request()` implementation, which sends POST `data` as form data.
- Both setters update local state and call `push_update()` only after the request returns without a transport exception or an API response containing `ok: false`.
- The port's exact supported-value check is not expected to reject values from its own selector, because the selector passes the exact constant from `ASPECT_RATIO_VALUES`.

Therefore, source comparison alone does not establish why the live processor value fails to change. Do not change the endpoint, encoding, or payload speculatively. The live request/response must be observed first.

### Next steps — in order

1. **Restore tolerant readback mapping.** Make the minimal `aspect_ratio_option()` correction described above and add regression tests. This addresses the confirmed initialization regression.
2. **Capture one live selection attempt.** On the local 0.2.0 branch, select a clearly different value (for example, Auto to 2.39) while capturing integration debug logs. Record:
   - selected UC option and mapped numeric value;
   - whether `set_aspect_ratio()` is entered and passes the connected/value guards;
   - exact HTTP method, URL, content type, and POST body sent to `/api/params`;
   - HTTP status and complete decoded response body;
   - whether the integration logs the success message or an exception/API rejection.
3. **Read back the processor immediately.** Independently request `GET /api/status` after the selection and record `params.aspect_force`. Compare it with the value before selection. Do not rely only on the integration's local `_aspect_ratio`, because the setter currently updates that optimistically after a non-rejected response.
4. **Compare with the known-working dev behavior.** If the live request from the port differs in URL, content type, body, or response handling, identify the exact source of that difference before changing code. If the request is identical but the processor does not apply it, verify the live API contract and the actual response semantics.
5. **Add a regression test for the discovered failure.** Tests must verify the actual request contract and response/readback behavior, not only a mocked method returning `{"ok": true}`.
6. **Re-run CI and physical validation.** Confirm initial option reflects the real current value; select each supported option (at minimum Auto and one non-Auto value); confirm the Tesseract Web UI and a fresh `/api/status` read both show the selected value; confirm subsequent integration refresh does not revert it.

### Guardrails for the corrective work

- Continue only on `feature/aspect-ratio-select-main-port`; `main` remains untouched.
- Keep the change isolated to Aspect Ratio behavior. Do not alter the 18 Number entities, their API scaling/validation/adjustment behavior, profile selector behavior, sensors, or polling cadence.
- Use `dev/framework-bootstrap` as a behavioral reference only; do not merge, rebase, or wholesale-copy it.
- Do not claim physical validation based on simulator or unit tests.
- No PR, merge, tag, or release is authorized by this investigation.

### Relevant source comparison

- Known-working development parser: https://github.com/joemacjr92/uc-intg-tesseract/blob/dev/framework-bootstrap/intg_tesseract/aspect_ratio.py
- Main-based port parser: https://github.com/joemacjr92/uc-intg-tesseract/blob/feature/aspect-ratio-select-main-port/intg_tesseract/aspect_ratio.py
- Main-based port setter: https://github.com/joemacjr92/uc-intg-tesseract/blob/feature/aspect-ratio-select-main-port/intg_tesseract/device.py
- Working branch: https://github.com/joemacjr92/uc-intg-tesseract/tree/feature/aspect-ratio-select-main-port


## Corrective implementation — floating-point readback

**Implemented on `feature/aspect-ratio-select-main-port`:**

- Restored `math.isclose(number, api_value, rel_tol=0, abs_tol=1e-6)` in `aspect_ratio_option()`.
- Retained the port's existing input validation: `None`, Booleans, non-numeric values, conversion failures, and non-finite numbers still map to an empty option.
- Added focused tests covering harmless floating-point representation noise within tolerance and values outside the tolerance.
- Kept the supported option list and API values unchanged.
- No write-path code was changed as part of this correction.

**Regression-test details:**

- Within tolerance: `2.3900000001` maps to `2.39`; `1.7800009` maps to `1.78`; `2.0000005` maps to `2.00`.
- Outside tolerance: `2.390002`, `1.7800011`, and `2.0000011` remain unknown.
- Invalid values (including Booleans and non-finite floats) remain unknown.

**Commit sequence:**

- Parser fix: `10fb4d893db0826bd21cd25d3c4d5088272ebf23`
- Regression tests: `fe0e7ab86f638beb75603128530e934529992fb6`

**Validation status:** GitHub Actions workflow run #121 completed successfully for commit `81891ef2b9d90d3ae937f0e8d0d0e84262356bfb`. The workflow compiled the Python sources and ran the complete `python -m unittest discover -s tests -v` suite successfully. The repository's Tests workflow does not include Ruff/lint, and no separate lint run is claimed. No simulator or physical Tesseract validation is claimed.

### Remaining work

1. If desired, run a separate Ruff/lint check locally; the repository's current GitHub Tests workflow covers compileall and the complete unittest suite but does not configure a lint step.
2. Review the branch diff against `main` and confirm the 18 Number definitions and unrelated behavior remain unchanged.
3. Confirm the local Windows checkout is on this branch and synchronized with the remote head. The local `C:\Users\josep\Projects\uc-intg-tesseract` checkout is not directly accessible from this session, so local status cannot be asserted here.
4. Continue the documented live write capture: select a different option, record the actual POST request/response, and immediately read `GET /api/status`. Do not alter the write path until this evidence identifies the cause.


## Physical validation follow-up — clean restart restored operation (2026-12-15)

### What happened

After updating the Tesseract IP address, the Remote advertised the Aspect Ratio Select entity, but selecting an option produced this UC API warning:

```text
Cannot execute command 'select_option' for
'select.tesseract_10_0_0_26.aspect_ratio': no configured entity found
```

The command was rejected locally by the Unfolded Circle runtime with a 404. It did not reach the Aspect Ratio selector handler or the Tesseract HTTP API. This was therefore not evidence of a bad `/api/params` request or an incorrect `aspect_force` payload.

A clean restart of the relevant components/equipment restored operation. The user reports that the integration is now working.

### Findings and limits

- The UC entity had been advertised as available, but the command router did not have a configured entity registered for it at that moment.
- Source inspection confirmed that the working branch registers `create_aspect_ratio_selects()` in `TesseractDriver`, and `TesseractAspectRatioSelect` supplies a `cmd_handler` for `Commands.SELECT_OPTION`.
- The same registration/handler pattern is present in `dev/framework-bootstrap`.
- A clean restart cleared the observed failure.
- **Root cause is not established.** The evidence is consistent with stale runtime/entity registration state after the IP/configuration change, but this remains a hypothesis, not a confirmed diagnosis.
- No code change was made in response to this 404. Do not add speculative registration workarounds or change the Tesseract API write contract based on this incident.

### Current validation status

- [x] Floating-point readback tolerance restored (`abs_tol=1e-6`).
- [x] Regression tests added for values inside and outside that tolerance.
- [x] GitHub Actions unit-test workflow #121 passed for the code/test changes.
- [x] User reports that a clean restart restored the integration/Remote operation.
- [ ] Record a fresh physical check that the Aspect Ratio Select initializes to the actual current Tesseract value after restart.
- [ ] Record a fresh physical check that changing an option updates Tesseract and survives the next normal status refresh.
- [ ] Confirm the remaining supported choices, or explicitly record a narrower smoke test if time is limited.
- [ ] Complete release-branch diff, packaging, and release workflow checks before creating the 0.2.0 draft release.

The restart recovery is a positive physical observation, but it does not by itself establish that every option was tested or that the original registration failure's root cause is known.

## Release-build handoff — version 0.2.0

The working branch currently declares version `0.2.0` in both `driver.json` and `pyproject.toml`.

The repository's `.github/workflows/build.yml` workflow is named **Build & Draft Release**. It:

1. Runs compileall and the full unittest suite.
2. Checks whether tag/release `v0.2.0` already exists.
3. Builds the ARM64 Remote-install bundle on an ARM64 GitHub runner.
4. Builds and pushes the multi-platform Docker image (`linux/amd64` and `linux/arm64`) to GHCR.
5. Creates a **draft** GitHub release with the install archive and SHA-256 checksum.

The workflow supports manual dispatch and checks out the selected ref. For a branch build, select `feature/aspect-ratio-select-main-port` in the Actions workflow's branch selector. The release action creates the `v0.2.0` tag at the workflow commit and creates a draft release; this is not a merge to `main` and does not publish the draft release.

Before dispatch, the new release-preparation session must verify the current branch/head, clean working tree, CI status, version consistency, whether `v0.2.0` is already tagged/released, and the diff against `main`. Do not merge to `main`. Do not publish the draft release without the user's explicit approval.
