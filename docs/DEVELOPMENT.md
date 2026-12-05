# Development roadmap

This roadmap reflects the released v0.1.1 integration and the remaining Preset/Profile API investigation. Keep development-only documentation and tests on development/documentation branches; do not merge them into `main` without explicit approval.

## Framework foundation

- [x] Python package, dependency metadata, and Unfolded Circle driver metadata.
- [x] Driver startup entry point and setup flow.
- [x] Setup connectivity probe using `GET /api/info`.
- [x] Shared asynchronous HTTP client with serialized requests.
- [x] Device connection/disconnection lifecycle.
- [x] Typed response parsing and validation primitives.
- [x] Unit-test and lint configuration with GitHub Actions CI.
- [x] Validate integration startup, setup, entity registration, and entity behavior in the UC simulator.

## API discovery

- [x] Capture initial `/api/info`, `/api/status`, `/api/hdmi`, and documented collection responses.
- [x] Capture initial `/api/events?since=0` envelope and representative event payloads.
- [x] Record current `params`, `limits`, and `defaults` separately.
- [x] Record initial Preset/Profile, scene, rules, health, app-list, and partial CEC responses.
- [ ] Capture playback/signal/status responses during HDR10, Dolby Vision, paused, and no-playback conditions.
- [ ] Further verify event cursor retention, gap handling, and reconnect recovery against real transitions.
- [ ] Verify enum labels and semantics before considering additional settings controls.
- [ ] Obtain authoritative Tesseract API documentation or firmware confirmation for Preset loading and Profile mapping selection.

## Implemented Remote functionality

### Playback and signal sensors

- [x] Implement 11 read-only playback sensors.
- [x] Implement 11 separate input/output signal sensors.
- [x] Use event-driven playback updates with a 2-second poll cadence.
- [x] Refresh input/output signal information independently every 30 seconds.
- [x] Handle initial state publication and reconnect synchronization.
- [x] Validate all 22 sensors and live signal values in the UC simulator.

### Picture controls

- [x] Implement 18 live Number entities for supported picture/tone-mapping controls.
- [x] Read current values and API limits from the Tesseract rather than assuming defaults.
- [x] Refresh Number values independently every 60 seconds.
- [x] Support slider/set-value and increment/decrement commands.
- [x] Validate requested values against the supported ranges and steps.
- [x] Convert Mid-tone Scaling between the Remote's 1–5 range and the API's 0–1 scale.
- [x] Keep Auto Black Floor on/off as a Boolean setting, not a Number entity.
- [x] Exclude Knee until its API parameter mapping is established.
- [x] Validate Number entity behavior in the UC simulator and complete the v0.1.1 release.

### Preset and Profile selection

- [x] Capture the documented `GET /api/presets` and `GET /api/profiles` response shapes.
- [x] Retain internal parsing/read support for saved Preset/Profile information.
- [x] Keep the selector implementation out of Remote entity registration.
- [ ] Obtain/confirm the live firmware contract for `POST /api/presets` with `action=load` and `name=<preset>`.
- [ ] Confirm whether documented fields must be sent as a form body rather than query parameters.
- [ ] Validate `POST /api/profiles` with `kind=<source-category>` and `preset=<name>`, including clearing a mapping.
- [ ] Record successful and failed response bodies and verify the resulting active Preset/Profile state.
- [ ] Determine whether Preset loading and Profile mapping are distinct user-facing operations.
- [ ] Only after hardware validation, design Remote-facing controls, state synchronization, and regression tests.

## Tests, CI, and release workflow

- [x] Add expanded unit-test coverage (PR #3; 11 new test files, 596 lines).
- [x] Keep tests out of ARM64 and Docker deployment artifacts.
- [ ] Review and merge PR #4, which adds a test gate before release build jobs. PR #4 is separate and must not be merged without explicit approval.
- [x] Publish v0.1.1; do not change its tag or release for documentation/test-only work.

## Current Remote entity scope

| Entity type | Count | Notes |
|---|---:|---|
| Playback sensors | 11 | Event-driven state |
| Input/output signal sensors | 11 | Separate signal snapshot |
| Number entities | 18 | Live picture/tone-mapping adjustments |
| Preset/Profile selector | 0 exposed | Internal selector code retained; live write contract unresolved |

