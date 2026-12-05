# Tesseract Video Processor Integration — Project Handoff

Repository: https://github.com/joemacjr92/uc-intg-tesseract

## Project scope

This is an **Unfolded Circle Remote 2/3 integration** for the Tesseract Video Processor. Keep this project separate from CouchOS integrations and repositories.

The current release is focused on live picture adjustments and playback/HDMI signal monitoring. Do not expose saved Preset/Profile selection on the Remote until the device API behavior has been documented and validated.

## Current release

- Latest published release: **v0.1.1**.
- Tag `v0.1.1` points to merge commit `a4acf873cd1da0fec21600f784f9e3c48b65272b` (PR #2).
- `driver.json` remains at version `0.1.1`.
- `pyproject.toml` still reports `0.1.0`; the release workflow uses `driver.json` for release versioning.
- Do not change release metadata or create a new release merely for test or documentation changes. Keep the existing `v0.1.1` release intact unless a versioned feature/fix is intentionally being released.

## Implemented integration functionality

### Picture controls

- Eighteen live Number entities expose the supported picture/tone-mapping controls.
- Current values are read from the Tesseract rather than populated with guessed defaults.
- Slider/set-value requests and increment/decrement commands are supported.
- Device-reported limits are used where available, and requested values are validated before writes.
- Mid-tone Scaling is presented on the Remote as 1–5 and converted to/from the API's 0–1 scale.
- Auto Black Floor on/off remains a Boolean setting, not a Number entity.
- Knee is not exposed because the captured API parameters do not establish which curve parameter maps to that UI control.

### Sensors

- Playback, HDMI input, and HDMI output sensors are implemented.
- Playback/event updates and signal refresh are handled independently.
- The simulator has been used to validate the integration entities and adjustments; physical-device validation was also completed for the picture-control feature.

### Presets and Profiles

- Internal support exists for reading saved profile information.
- Profile selection is not registered as a Remote-facing entity.
- The integration does not currently select or load a saved Preset or Profile.
- Do not infer that profile-listing support implies a selection/load API.

## Test coverage and CI

### PR #3 — Expanded unit test coverage

- PR: https://github.com/joemacjr92/uc-intg-tesseract/pull/3
- Squash-merged into `main`.
- Merge commit: `3934d448be0b300b5a3cf399c73431df59addc2f`.
- Added 11 test files and 596 lines; no integration implementation was changed.
- Existing `tests/test_number_parser.py` was preserved.
- GitHub Actions tests passed: https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/47456403271
- Tests are excluded from the ARM64 and Docker deployment artifacts.

### PR #4 — Run tests before release builds

- PR: https://github.com/joemacjr92/uc-intg-tesseract/pull/4
- Head branch: `ci/build-after-tests`.
- Head commit: `470b9028f37b48f5f9f2618565adb96c81763ea9`.
- Base: `main`, at `3934d448be0b300b5a3cf399c73431df59addc2f` when the PR was created.
- Status at last review: **open, not merged**.
- Adds unit tests as the first job in the Build & Draft Release workflow. The version check depends on successful tests, so ARM64, Docker, and draft-release jobs are gated by the test result.
- The standalone Tests workflow excludes pushes to `main` to avoid duplicate testing after a merge; PRs and other branch pushes still run it.
- GitHub Actions cannot express a `needs:` dependency across separate workflows, which is why the tests were added to the build workflow itself.
- Before merging, inspect the current PR checks and confirm the intended workflow behavior. Do not merge without explicit approval.

Build workflow run after PR #3: https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/47456403285. It detected that `v0.1.1` already exists and skipped the ARM64, Docker, and release jobs; this was expected and did not create a new release.

## Documentation work in progress

- The working documentation branch is `docs/preset-profile-api-next-steps`.
- The README on that branch now has a **Development status and next steps** section describing the missing Preset/Profile selection capability and the API research needed.
- PR #5, which had proposed those README edits against `main`, has been closed. The branch is retained; no documentation changes were merged into `main`.
- A dedicated handoff document is being maintained here so future work can resume without relying on chat history.
- Keep documentation and development notes on the documentation/development branch. Do not merge them into `main` unless explicitly requested.

## Next development milestone: document and validate Preset/Profile selection API

Obtain the Tesseract Video Processor API documentation for selecting Presets and Profiles. Review and record:

1. The endpoint or command for selecting an existing Preset.
2. The endpoint or command for selecting an existing Profile.
3. The HTTP method, URL/path, query parameters, and request body for each operation.
4. How available Presets and Profiles are enumerated and identified.
5. How the currently active Preset/Profile is reported.
6. Whether Preset selection and Profile selection are distinct operations, and what each changes on the processor.
7. Success responses, validation errors, and device-side failure responses.

After reviewing the documentation:

- Distinguish confirmed API behavior from assumptions or undocumented behavior.
- Validate each operation directly against the physical Tesseract before implementing Remote-facing controls.
- Record request/response examples with sensitive information removed.
- Determine how selection state should be synchronized back to the Remote.
- Only then design the appropriate Remote entity/control model and tests.

## Working conventions and safeguards

- Verify the current GitHub branch, commit, PR state, and workflow checks before making changes or describing repository state.
- Keep `main` clean and avoid putting development-only notes/tests into production artifacts.
- Do not change the published `v0.1.1` tag or release.
- Do not merge PRs or create releases without explicit instruction.
- Preserve the current behavior of the eighteen picture Number entities and sensor groups while investigating Preset/Profile selection.
- Keep the README user-focused; put implementation details, API findings, and handoff material in development documentation.
