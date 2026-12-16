# Tesseract VP integration — development handoff

**Purpose:** This is the starting point for future development sessions. Read this document before changing code. It records the branch strategy, the `dev/framework-bootstrap` audit, the current implementation contract, known limitations, and validation rules.

Repository: [joemacjr92/uc-intg-tesseract](https://github.com/joemacjr92/uc-intg-tesseract)  
Local Windows checkout: `C:\\Users\\josep\\Projects\\uc-intg-tesseract`

## 1. Source of truth and branch policy

The user wants GitHub to remain authoritative ("remote is king"). Fetch and inspect remote refs before assuming the local checkout is current.

| Branch | Role | Rules |
|---|---|---|
| `main` | Release-ready baseline / release target | Do not commit, merge, tag, release, or otherwise change without explicit approval. |
| `feature-validation` | Runtime implementation and validation | Runtime code changes are developed and validated here first. |
| `tests-and-docs` | Tests, CI, development tooling, documentation, handoff | Keep runtime files byte-for-byte identical to `feature-validation`. Do not use this branch as a separate runtime implementation. |
| `dev/framework-bootstrap` | Historical development branch under audit | Preserve it. Do not merge, delete, reset, or align it without explicit direction. |

### Branch baseline established during the audit

- `feature-validation` was created from `main` at `1ffadab20601b8e50f0f507be9c17634d28f355e`.
- At the audit checkpoint, GitHub compare reported `feature-validation` identical to `main` (0 ahead / 0 behind).
- `tests-and-docs` was also created from that same main commit, then received five documentation/tooling commits. At that checkpoint it was 5 ahead / 0 behind `main`.
- These are recorded checkpoints, not a promise that the branches have not moved since. Always re-check current remote heads before starting work.

### Runtime change workflow

1. Inspect the current remote `feature-validation` and `tests-and-docs` heads.
2. Implement runtime changes on `feature-validation`.
3. Run targeted tests, the full unit suite, compile checks, and simulator/physical validation as appropriate.
4. Once the runtime change is ready, mirror the exact runtime files to `tests-and-docs` so runtime paths are byte-identical across the two branches.
5. Put tests, CI, docs, and handoff updates on `tests-and-docs`.
6. Do not merge either branch into `main`, create a tag, or publish a release without explicit approval.

Do not wholesale-merge the divergent historical branch into either active branch. Do not cherry-pick history simply because a commit is ahead on the old branch; inspect the actual file-level change first.

## 2. Audit of `dev/framework-bootstrap`

There was no remote branch named exactly `dev`; the relevant branch was `dev/framework-bootstrap`.

At the audit checkpoint:

- `main`: `1ffadab20601b8e50f0f507be9c17634d28f355e`
- `dev/framework-bootstrap`: `52e81124f17bf090c86e26214f10f873a1fc2727`
- Merge base: `ddddceac0ef779e47ed9d5d5f50ab2a6214222d1`
- GitHub compare reported the dev branch 125 commits ahead and 79 behind main.

**Important interpretation:** the commit-count divergence did not mean the old branch contained 125 commits of newer functionality. File-level inspection showed it was an earlier framework/bootstrap implementation. Current `main` had since gained important runtime work, including eighteen Number controls and the Aspect Ratio Select. The old runtime must not replace current runtime code.

### What was preserved on `tests-and-docs`

- `API.md` — the Tesseract HTTP API reference copied from the old branch.
- `docs/API_DISCOVERY.md` — observed API response structures, settings, limits, event behavior, and discovery notes copied from the old branch.
- `docs/ARCHITECTURE.md` — rewritten to describe the current main-based runtime, not the stale bootstrap architecture.
- `pyproject.toml` — optional pytest / pytest-asyncio / Ruff development dependencies and tool configuration.
- `.github/workflows/tests.yml` — validation workflow extended to install development dependencies and run Ruff in addition to compile and unit tests.

### What was not copied

- The old runtime implementation was not promoted.
- Old architecture and development documents were not copied unchanged because they were stale.
- The old handoff was treated as historical context, not as current instructions.
- Old test cases were not bulk-copied without review.
- `dev/framework-bootstrap` itself was left untouched.

The original preservation commits were:
- `0b6e32525ddadbb6f8c5cbdd3ad392adce194126` — API reference
- `a3376a90c959b152d61791c9474220228b56154f` — API discovery notes
- `affc9fc52890b7f634d1c5f9238727ab73d18bbc` — current architecture document
- `431269523f0adaf91187df2b4eefee5df3532ec3` — development dependencies and Ruff configuration
- `a8ac9fbc49c823312d7e0334263332bf9ca5e918` — CI lint step

## 3. Current runtime contract

This section summarizes the runtime present on the main-based baseline used to create the active branches. Before relying on it for a new task, compare the current `feature-validation` source with this snapshot.

### Architecture

- `TesseractApiClient` owns one `aiohttp` session and serializes all HTTP requests. It accepts GET and POST, uses the `/api/` base path, and normalizes transport / HTTP / malformed-JSON errors.
- `TesseractDevice` owns device lifecycle and coordinates playback events, signal snapshots, tone-control state, profile metadata, and entity updates.
- Parsers validate and normalize device payloads; entities consume parsed state rather than parsing API responses themselves.
- Playback, signal, and control snapshots are kept separate so a failure refreshing one group does not unnecessarily take down the others.

### API sources and refresh cadence

| Data | Endpoint | Cadence / behavior |
|---|---|---|
| Playback state | `GET /api/events?since=<cursor>` | Poll every 2 seconds; advance the event cursor and detect gaps. |
| Input/output signal details | `GET /api/info` | Refresh every 30 seconds; retain the last valid snapshot on failure. |
| Tone controls and aspect override | `GET /api/status` | Refresh every 60 seconds; retain last valid values on failure. |
| Saved preset names | `GET /api/presets` | Loaded during connection; failure does not block monitoring. |

The processor handles requests serially, so keep a single shared client and conservative request frequency. The event endpoint is incremental polling, not an SSE stream.

### Exposed entities

- **Playback sensors:** 11 read-only sensors sourced from `/api/events`.
- **Signal sensors:** 11 read-only sensors sourced from `/api/info`, with input and HDMI output kept distinct.
- **Picture controls:** 18 Number entities defined by `intg_tesseract/number_specs.py`.
- **Aspect Ratio:** one Select entity for the forced aspect-ratio override, sourced from `params.aspect_force` in `/api/status`.

The eighteen Number controls are: Brightness, Punch, Highlights, Highlight Colour, Shadows, Depth, Scene Brightness, Mid-tone Scaling, Mid-tone Contrast, Highlight Brightness, Highlight Dimming, White-hot, Clip Guard, Shadow Depth, Shadow Detail, Deep Lift, Auto Black Floor Limit, and Auto Black Floor Speed.

The current Number specs define user-facing ranges, steps, decimal precision, API parameter keys, scaling/offsets, and special adjustment direction. Mid-tone Scaling is presented as 1–5 and converted to the API's 0–1 scale. Do not infer a control mapping from a UI label alone; use the specs and captured API evidence.

### Important write semantics and safety

- A connection, poll, or entity state synchronization must not write settings.
- Writes occur only in response to an explicit entity command.
- A Number write sends only the selected parameter.
- Absolute Number values are checked for finite numeric type and live min/max bounds, then rounded to the control's precision and converted to API units. Do **not** require absolute values to lie on a step grid: valid device values can be off that grid (for example, Deep Lift 0.70).
- Increment/decrement refreshes current status before calculating the target, validates the requested adjustment against the configured step, and honors per-control adjustment direction.
- Aspect Ratio writes only `aspect_force` and only a known supported value. Current choices are Auto, 1.78, 1.85, 2.00, 2.20, 2.39, and 2.76. Unknown device values must remain unknown; do not map them to a guessed option.
- Do not add POST requests to unit tests or automated validation against a live processor. Use mocks for writes and reserve live writes for user-directed hardware validation.

### Deliberate scope boundaries / unresolved items

- The saved-profile API can be read and a device method for loading a preset exists, but profile selection is not currently registered as a Remote entity in this baseline. Do not assume profile loading is a finished user-facing feature.
- The captured API evidence does not establish a safe mapping for the UI's Knee control; it is not exposed.
- Auto Black Floor on/off is a Boolean setting and is not one of the eighteen Number entities.
- Keep runtime aspect-ratio reporting distinct from the forced `aspect_force` override. The Select controls only the latter.
- Treat `API.md` and `API_DISCOVERY.md` as documentation of the observed API, not an unconditional guarantee for every firmware version. Verify uncertain fields, limits, and write semantics against the actual device before implementing them.

## 4. Documentation map

- [`API.md`](../API.md) — canonical upstream endpoint and request reference, updated 2026-12-15.
- [`docs/API_DISCOVERY.md`](API_DISCOVERY.md) — captured observations and response examples.
- [`docs/REMOTE_FEATURE_REVIEW.md`](REMOTE_FEATURE_REVIEW.md) — 2026-12-15 review of Remote-appropriate API features and the proposed DTM preset recall work.
- [`docs/ARCHITECTURE.md`](ARCHITECTURE.md) — current component boundaries and runtime behavior.
- [`README.md`](../README.md) — user-facing features, setup, and troubleshooting.
- Runtime source of truth: `intg_tesseract/`.
- Unit tests: `tests/`.

When these documents disagree with current runtime code or tests, do not silently guess. Identify the discrepancy, inspect the API evidence, and update the relevant documentation after the behavior is resolved.

## 5. Validation status and CI

The validation workflow on `tests-and-docs` uses Python 3.11 and runs:
1. Install the project with `.[dev]`.
2. `python -m compileall -q intg_tesseract tests`.
3. `python -m unittest discover -s tests -v`.
4. `ruff check .`.

At the initial Ruff-enabled workflow run (run **131**, commit `a8ac9fbc49c823312d7e0334263332bf9ca5e918`):
- Dependency installation: passed.
- Compile check: passed.
- Unit tests: **69 passed**.
- Ruff: failed on one import-order finding (`I001`) in `intg_tesseract/driver.py`.

The runtime file was intentionally not reformatted on this branch because runtime must remain byte-identical to `feature-validation`. The Ruff configuration therefore has a narrow, documented per-file exception for that existing import-order finding; all other selected Ruff checks remain enabled. The follow-up workflow run **132** passed at commit `fd4979b7c418fd391f48753248469d467512597e`: compile, all 69 unit tests, and Ruff passed. Later documentation-only commits also triggered CI; check the latest branch-head run before beginning a new task.

Validation evidence must be labeled accurately:
- **Unit tests / CI** prove mocked and isolated behavior only.
- **Simulator** proves the supported behavior in the simulator, not on a physical Remote.
- **Physical Remote** proves the UC entity and UI behavior on actual hardware.
- **Live Tesseract** proves the device API behavior against the actual processor.

Never report one level as proof of another. Record the exact commit and checks that passed.

## 6. Rules for the next development task

Before coding:
1. Fetch remote branches and inspect their current heads.
2. Read this handoff, `docs/ARCHITECTURE.md`, and the relevant API discovery section.
3. Confirm the task belongs on `feature-validation` (runtime) or `tests-and-docs` (tests/docs/tooling).
4. Inspect current tests and current runtime before proposing a change; do not assume this handoff supersedes newer code.

During and after coding:
- Make small, reviewable changes.
- Add regression tests for behavior changes and edge cases.
- Preserve unknown/unavailable semantics; never invent defaults or enum mappings.
- Keep API requests serialized and conservative.
- Keep runtime changes mirrored byte-for-byte between `feature-validation` and `tests-and-docs`.
- Update this handoff and architecture/API docs when decisions, behavior, validation evidence, or known limitations change.
- Do not merge, rebase divergent histories, force-push, tag, release, or modify `main` without explicit approval.


## 7. Preset/Profile investigation roadmap and historical handoff

The earlier documentation branch `docs/preset-profile-api-next-steps` contained a development roadmap and a project handoff written around the v0.1.1 release. Their useful decisions and history are consolidated here; the old branch is not the current source of truth.

### Current roadmap

**Completed foundation and current Remote functionality**
- Package metadata, driver startup, setup connectivity probe, shared serialized HTTP client, lifecycle, and typed parsing.
- Playback/event monitoring and separate input/output signal monitoring.
- Eighteen live Number controls, including Mid-tone Scaling conversion and explicit-only writes.
- Aspect Ratio Select for the forced `aspect_force` override.
- Unit-test and lint configuration, CI validation, simulator validation, and v0.1.1 release.

**Preset / DTM / Profile validation still outstanding**
- The canonical `API.md` now includes the newer upstream API reference, including full presets, three DTM preset slots, direct preset loading, and profile mappings.
- Treat these as documented request contracts, not proof of live firmware behavior.
- Capture success and failure responses for full-preset loading, DTM slot loading, and profile mapping writes.
- Verify active settings and state convergence after each operation; keep full presets, DTM presets, and profile mappings distinct.
- Only after physical-device validation, design Remote-facing controls, state synchronization, and regression tests.

**Other discovery / validation work**
- Capture `/api/info`, `/api/status`, and `/api/events` during HDR10, Dolby Vision, paused, and no-playback conditions where those observations are still needed.
- Verify event cursor retention, gap handling, and reconnect recovery against real transitions.
- Verify enum labels and semantics before exposing additional settings.
- Inspect other documented read endpoints only when tied to an agreed feature; defer broad CEC, image-analysis, and backup exploration.

### Preset / DTM / Profile findings carried forward

The canonical `API.md` now reflects the newer upstream API reference and documents these distinct concepts:
- **Full presets:** named collections of all settings, including load/save/delete operations.
- **DTM presets:** three numbered slots containing tone-mapping settings only, with separate slot load/save/delete operations and a direct `?dtm=1|2|3` recall route.
- **Profiles:** mappings from source categories (`game`, `hdmi`, `film`, `video`, `sdr`) to full presets.

The earlier query-string full-preset attempt returned HTTP 200 but an application-level error (`{"ok":false,"error":"give the preset a name"}`). The newer direct-load route, DTM slot operations, and profile writes have not yet been confirmed by a successful live response and verified state convergence on the physical processor. Keep these features distinct and do not expose them as Remote controls until validated. For a Remote-oriented feature review, named DTM preset recall is a promising candidate; preset editing, profile administration, and fine-grained calibration remain out of scope unless a clear use case emerges.

### Historical release and pull-request record

The prior handoff recorded:
- v0.1.1 as the latest published release at the time; `driver.json` reported 0.1.1 while `pyproject.toml` still reported 0.1.0, with release versioning driven by `driver.json`.
- PR #3 expanded unit coverage with 11 test files and 596 lines, without changing integration implementation. It was squash-merged at `3934d448be0b300b5a3cf399c73431df59addc2f`.
- PR #4 added a test gate before ARM64, Docker, and draft-release jobs. It was merged at `6a0ddaa8301c0b15eabd28764526037d1f38386c`.
- PR #5 proposed README Preset/Profile next-step documentation against `main`, was closed without merging, and its branch was retained for continued documentation work.
- A subsequent build run detected the existing v0.1.1 tag and skipped ARM64, Docker, and draft-release jobs as expected; it did not create a new release.

These are historical checkpoints, not assertions about current release or PR state. Verify current GitHub releases, tags, PRs, and workflow runs before acting on them. Do not modify published tags/releases or merge PRs without explicit approval.

## 8. Remote-oriented API review and next DTM task

The 2026-12-15 review is recorded in [`docs/REMOTE_FEATURE_REVIEW.md`](REMOTE_FEATURE_REVIEW.md). Read it before starting the DTM work.

Key conclusions:

- The current integration has 44 entities: 22 sensors, 18 Number controls, one Aspect Ratio Select, and three DTM preset recall Buttons.
- Keep the existing polling architecture and Aspect Ratio Select.
- Do not add more fine-grained Number entities; the current set is already extensive for a Remote.
- DTM preset recall is the strongest next Remote-oriented feature candidate.
- If physical validation succeeds, expose three momentary Buttons for DTM slots 1, 2, and 3.
- Do not create a DTM Select or active-slot sensor unless the API provides authoritative active-slot state.
- Do not expose save/delete operations, full preset/profile administration, or unrelated advanced API features as part of this task.

**Historical note:** this was the prerequisite before the physical API acceptance checks recorded in Section 9. API acceptance is now complete; DTM parameter convergence and actual HDR10 image-processing behavior remain unverified. Do not use save/delete routes.

For implementation, runtime changes belong on `feature-validation`; tests and documentation belong on `tests-and-docs`, with runtime files mirrored byte-for-byte. Preserve the branch protections and approval requirements in Section 1.



## 9. DTM preset recall — latest validation and implementation handoff (2026-12-15)

Read `docs/REMOTE_FEATURE_REVIEW.md` for the full feature review and test transcript. This section records the current state so the next session can proceed without repeating the hardware discovery checks.

### Physical API validation completed

The active Tesseract address used was `10.0.0.16:8090`. Older references to `10.0.0.21` in earlier notes are historical and are not the current address for this test.

- TCP port 8090 reachable from the PC (`10.0.0.20`).
- `GET /api/status?lite=1` succeeded; no HDR10 video was active at the time, and status reported `dtm.active=false` / `reason=no HDR10 video yet`.
- `GET /api/dtm-presets` returned HTTP 200 and three slots: `[{"slot":1,"name":"DTM 1"},{"slot":2,"name":"DTM 2"},{"slot":3,"name":"DTM 3"}]`.
- Each recall request returned `ok=true` while idle: `GET /api/preset?dtm=1`, `?dtm=2`, and `?dtm=3`.

**Evidence boundary:** API reachability, slot discovery, and application-level acceptance of all three recall commands are confirmed. Active DTM parameter convergence and actual HDR10 image-processing effect are not confirmed; no HDR10 content was playing and no before/after parameter comparison was captured. Save/delete operations were not called.

### Agreed implementation scope

Implement exactly three momentary Button entities:

- Load DTM Preset 1
- Load DTM Preset 2
- Load DTM Preset 3

Use the existing serialized `TesseractApiClient`. Discover slots through `GET /api/dtm-presets` and recall through `GET /api/preset?dtm=<slot>`. Add a parser and device-level methods as appropriate, then register the buttons in the driver.

Explicit exclusions: no DTM Select, no active-slot sensor/state, no save/delete operations, no full preset or profile administration, no parameter comparison UI, no empty-slot population, and no new polling loop or HTTP client.

### Next-session implementation checklist

1. Re-read this handoff, `docs/REMOTE_FEATURE_REVIEW.md`, `API.md`, and relevant API discovery notes.
2. Re-check GitHub branch heads and inspect the latest runtime source/tests; do not rely on stale branch snapshots.
3. Implement runtime only on `feature-validation`.
4. Add focused mocked tests for discovery response parsing, all three exact recall requests, application-level failure, malformed responses, transport errors, and disconnected behavior.
5. Run compile, full unit tests, Ruff, and simulator checks.
6. Mirror runtime files byte-for-byte to `tests-and-docs`; put tests/docs/handoff updates there.
7. Complete physical Remote validation. When HDR10 playback is available, separately verify parameter convergence and real processing effect.

Do not modify `main`, merge branches, tag, release, force-push, or perform unrelated refactoring without explicit approval. GitHub is the source of truth; do not require local checkout work unless needed and agreed.


## 10. DTM Button implementation — current handoff (2026-12-15)

The DTM preset recall feature is implemented on `feature-validation` and mirrored byte-for-byte to `tests-and-docs`.

### Runtime files

- `intg_tesseract/dtm_parser.py` — validates the `slots` array and returns API-provided names keyed by unique slot numbers 1–3.
- `intg_tesseract/dtm_button.py` — creates exactly three momentary Button entities.
- `intg_tesseract/device.py` — discovers slots once during connection setup and recalls a discovered slot through the shared API client.
- `intg_tesseract/driver.py` — registers the three Buttons.

### Entity behavior

- IDs: `button.<device_identifier>.dtm_preset_1`, `_2`, and `_3`.
- Display names: the exact `name` returned by `/api/dtm-presets` for each slot. The earlier generic labels were an incomplete first implementation and have been superseded.
- Entity IDs remain `button.<device_identifier>.dtm_preset_1`, `_2`, and `_3`; the corresponding Remote actions are generic slot-based controls.
- Pressing a button sends `GET /api/preset?dtm=<slot>`.
- A successful command requires an object response with `ok: true`.
- Discovery errors retain the last valid names and do not block normal device connection. Buttons remain unavailable while the device is disconnected; slot availability follows the latest successful discovery.
- No extra polling, HTTP client, active-slot sensor, Select, save/delete, or preset administration was added.

### Tests and current validation

The following focused tests are on `tests-and-docs`:

- `tests/test_dtm_parser.py`
- `tests/test_dtm_device.py`
- `tests/test_dtm_button.py`

The first button-test CI run exposed two test-harness issues: framework entity updates require a registered API instance, and localized entity names are dictionaries. The test was corrected to stub the update call and inspect the English name. The next full `tests-and-docs` CI run is the authoritative check for the corrected test set.

The current `feature-validation` workflow runs compile and unit tests. The `tests-and-docs` workflow additionally runs Ruff. Record exact workflow results before claiming CI success.

### Follow-up: generic command names and simulator validation (2026-12-15)

- The first implementation used generic slot labels. The user later clarified that button names must come from the API; this generic-label behavior is superseded by Section 11.
- Kept the stable entity IDs `button.<device_identifier>.dtm_preset_1`, `_2`, and `_3` unchanged.
- Updated `tests/test_dtm_button.py` to assert the generic display names.
- User confirmed all three DTM buttons are working in the UC simulator.
- The buttons initially appeared unavailable because the Tesseract Cube's IP address had changed; correcting the configured IP resolved availability. This was a connectivity/configuration issue, not a simulator Button defect.
- No `main` changes or branch promotion were made. CI must be checked after these updates; the simulator validation is user-confirmed.

### Still outstanding

1. Confirm the latest `tests-and-docs` CI result (compile, full unit suite, Ruff).
2. Validate the renamed entities and presses on the physical Unfolded Circle Remote.
3. Separately, with HDR10 playback active, compare relevant DTM parameters before/after recall and assess actual image-processing behavior.
4. With HDR10 playback active, compare relevant DTM parameters before/after recall and assess actual image-processing behavior.

The live API acceptance checks are complete and must not be repeated unnecessarily. Do not modify `main`, merge/promote branches, tag, or release without explicit approval.


## 11. DTM preset names — API-driven entity definitions (2026-12-15)

The user clarified that the DTM button labels must be the names returned by the Tesseract API. This is the intended behavior; generic labels such as `DTM Preset 1` are only a fallback before the first successful discovery.

### Runtime contract

- `parse_dtm_presets()` returns a mapping of numeric slot to API name: `{1: "...", 2: "...", 3: "..."}`.
- Slot numbers remain the stable identity and recall key. Display names never determine which slot is loaded.
- Entity IDs remain `button.<device_identifier>.dtm_preset_1`, `_2`, and `_3`.
- The button entity definition is refreshed when its API-provided name changes. The pinned `ucapi-framework==1.10.0` includes `BaseIntegrationDriver.update_entity()`; the device exposes its driver reference, and the existing entity definition can be updated without replacing its identity.
- Discover on initial connection and reconnection only. Periodic rediscovery is a future enhancement, not part of the current implementation.
- If discovery fails, retain the last valid name mapping. Do not clear valid names because of a transient API or parsing failure.
- On disconnect, retain names but mark buttons unavailable through the normal entity state synchronization.
- Do not add a DTM active-slot sensor, Select, save/delete actions, or another polling loop/client.

### Runtime changes

- `intg_tesseract/dtm_parser.py`: retains and validates each slot's non-empty string `name`.
- `intg_tesseract/device.py`: stores the slot/name mapping, exposes a name lookup, refreshes it on connection, publishes changes, and retains the last valid mapping on failure/disconnect.
- `intg_tesseract/dtm_button.py`: initializes from the discovered name or a temporary fallback, and uses `driver.update_entity(self)` when the API name changes.
- `intg_tesseract/driver.py`: no change expected; the three stable entities remain registered as before.

### Tests

Updated focused tests on `tests-and-docs` cover:

- Parsing and sorting slot/name pairs, including exact name preservation.
- Rejection of malformed, missing, empty, or non-string names.
- Successful discovery, unchanged-name suppression, and retention after discovery failure.
- Stable entity IDs with API-provided display names.
- Publishing a changed entity definition once, without redundant updates.
- Correct numeric slot recall and disconnected/unavailable behavior.

### Synchronization policy

Names changed in the Tesseract UI are reflected after the next integration reconnect. Periodic rediscovery can be introduced later if the user finds reconnect-based synchronization insufficient. Do not add it without revisiting request frequency and the processor's serialized API constraint.

### Current validation boundary

The earlier simulator confirmation applies to the original generic-name buttons and their slot recall. It does not validate this new dynamic-name update path. The updated tests and CI must pass, followed by simulator validation and physical Remote validation. HDR10 parameter convergence and actual processing behavior remain separate outstanding checks.

### CI follow-up after the API-name correction

- The feature-validation push workflow completed successfully on the runtime update commit `bcd5cf187f12d84f26d543137891abc3c975e362` (run 187).
- The first `tests-and-docs` run after mirroring the runtime failed one test: the button recall test fixture had not populated discovered slot names, so the new availability guard correctly rejected the command.
- Fixed the fixture to supply all three discovered slot/name pairs in commit `52e925e613ac33ab72cab5c37d6efaa1325a0b2e`.
- The corrected test commit passed `tests-and-docs` CI run **198**: compile succeeded, all **88 unit tests passed**, and Ruff reported `All checks passed!`.


## 12. DTM feature closure and next API review (2026-12-15)

### Accepted DTM outcome

The user confirmed:
- The three button display names are sourced from the API response to `GET /api/dtm-presets`.
- Pressing each button changes/recalls the corresponding preset on the Tesseract device.
- A changed preset name is not reflected until the integration is reloaded. This is acceptable and is the agreed synchronization behavior for now.
- No physical Unfolded Circle Remote validation will be performed.
- No HDR10 playback validation will be performed. Any failure of Tesseract to apply the recalled DTM configuration during HDR10 processing is considered a Tesseract issue, not an integration acceptance requirement.

**DTM is complete and accepted.** Do not add periodic discovery, polling, a Select, active-slot state, save/delete operations, or additional validation unless explicitly requested.

### Corrected evidence classification

The API calls were previously verified on the physical Tesseract at `10.0.0.16:8090`; the user has now also confirmed the integration's API-derived names and button-triggered preset change. Do not overstate this as HDR10 processing validation. The accepted feature criteria are satisfied without it.

The CI evidence remains:
- `feature-validation` run 187 passed at `bcd5cf187f12d84f26d543137891abc3c975e362`.
- `tests-and-docs` run 198 passed at `52e925e613ac33ab72cab5c37d6efaa1325a0b2e`: compile, 88 unit tests, Ruff.
- Runtime files were previously verified byte-for-byte identical between `feature-validation` and `tests-and-docs`.

### Next API feature review

See `docs/REMOTE_FEATURE_REVIEW.md` Section 10 for the candidate inventory and rationale. The leading candidate for investigation is PJLink picture blank/unblank (`POST /api/pjlink?do=blank|unblank`), subject to confirming a real use case and avoiding duplication with existing Sony projector controls/activities.

Other capabilities remain deferred: PJLink power/mute, full presets, profile mappings, scenes/app launching, CEC commands, Cube sleep, and IR management. Lens memory is excluded for the current Sony VPL-XW5000ES setup. Calibration/LUT/waveform/histogram features remain outside routine Remote scope.

No implementation of any new candidate is authorized by this review. Runtime work still belongs on `feature-validation`; tests/docs on `tests-and-docs`; no changes to `main`, promotion, merge, tag, or release without explicit approval.


## 13. Native OSD and navigation controls (2026-12-16)

The user selected a focused set of native Remote Button controls:

- One **OSD** Button that toggles visibility (not a Switch and not separate Show/Hide buttons).
- Six navigation Buttons: **Up, Down, Left, Right, Select, Back**.
- No OSD state sensor and no arbitrary Android key-code control.

The design and test plan are documented in [Native OSD and navigation controls](NATIVE_OSD_CONTROLS.md). The Remote feature inventory was updated to reflect this selection.

**Implementation is not yet authorized to proceed past the discovery gate.** The API reference documents explicit show/hide commands and top-level `osd` / `osd_wanted` status fields, but does not define their semantics sufficiently to guarantee a correct toggle. First perform and record live status captures with the OSD hidden and visible, including validation of `GET /api/status?tv=1`. Only implement a toggle if the observation reliably represents actual visibility; otherwise return to the user with the limitation rather than guessing.

The six navigation key codes are fixed by the Android API mapping in the design document. Runtime implementation, once the OSD visibility gate is resolved, belongs on `feature-validation`; documentation and authoritative tests belong on `tests-and-docs`. Do not modify `main` or perform release/promotion actions without explicit approval.


## 14. OSD toggle contract clarified (2026-12-16)

The user has explicitly decided that the Tesseract status field `osd` is the visibility indicator and that `osd == 0` means the OSD is off. Proceed on this agreed assumption; do not block implementation on further live API discovery.

Implementation contract:
- On each OSD Button press, fetch fresh `GET /api/status?lite=1`.
- `osd == 0`: send `POST /api/osd?show=1`.
- `osd == 1`: send `POST /api/osd?show=0`.
- Missing, malformed, or non-binary values, or a failed status request: fail safely without sending the OSD command.
- Do not use `osd_wanted`, a cached status value, or `?tv=1` as the toggle source.
- Serialize the read/decide/write sequence to prevent concurrent button presses racing.
- No OSD state sensor, Switch entity, or separate Show/Hide buttons.

This is the user's accepted working assumption, not a newly captured physical-device verification. The full seven-Button design and test plan remain in [Native OSD and navigation controls](NATIVE_OSD_CONTROLS.md). The six navigation actions and their fixed Android key codes are unchanged. Continue implementation on `feature-validation`, documentation/tests on `tests-and-docs`, and leave `main` untouched absent explicit approval.


## 7. Native OSD and navigation Buttons — implementation handoff (2026-12-16)

### Approved behavior

The feature adds exactly seven native momentary Button entities: OSD, Up, Down, Left, Right, Select, and Back. There is no OSD sensor, Switch, separate Show/Hide control, arbitrary Android key-code entity, or background polling task.

The OSD working contract is user-directed: read top-level `osd` from a fresh `GET /api/status?lite=1`; numeric 0 means off and numeric 1 means on. Off sends `POST /api/osd?show=1`; on sends `POST /api/osd?show=0`. Do not use `osd_wanted`, cached state, or `?tv=1`. This is an accepted integration assumption, not independent physical-firmware verification.

Navigation uses `POST /api/key?code=<keycode>` with fixed mappings: Up 19, Down 20, Left 21, Right 22, Select 23, Back 4.

### Runtime implementation

- `intg_tesseract/device.py`: `toggle_osd()` and `send_navigation_key()`; all HTTP remains device-owned and uses the shared `TesseractApiClient`.
- OSD read/decide/write is protected by a dedicated `asyncio.Lock`; serializing individual API requests is not sufficient to prevent concurrent toggle races.
- Both writes require a JSON mapping with `ok is True`; transport, malformed-response, and API rejection paths return failure.
- `intg_tesseract/native_button.py`: generic `TesseractNativeButton` and fixed seven-button factory.
- `intg_tesseract/driver.py`: registers the native button factory alongside existing entities.
- Existing DTM buttons, sensors, numbers, and Aspect Ratio Select are unchanged.

### Branch checkpoints and commits

At the start of implementation:
- `main`: `1ffadab20601b8e50f0f507be9c17634d28f355e` (untouched).
- `feature-validation`: `bcd5cf187f12d84f26d543137891abc3c975e362`.
- `tests-and-docs`: `be3830d0bb85e08f3fd248605384c1d0f81b5442`.

Runtime implementation commits on `feature-validation`:
- `b4d61596f69128f37f911ba317c151ceed5f6a10` — device methods and serialized OSD toggle.
- `029916e9ec1c413ffa98901574f651973ccf8934` — driver registration.
- `553ec20d662e45c4fe4f91e6880d10b24eb26c5a` — native button module.

Mirrored runtime commits on `tests-and-docs`:
- `fc4e173a748d81dc7114116186225a2d1850ef80` — device.
- `81ebc00484cfa614fd46b2f5c77ca36214ced9e8` — driver.
- `874902851aaf6049a72d97f0713a91a84d535daf` — native button module.

Tests added on `tests-and-docs`:
- `tests/test_native_button.py` — seven entities, IDs/names/actions, availability, PUSH handling, unsupported commands.
- `tests/test_native_controls_device.py` — OSD transitions, invalid state, failure/rejection, disconnected behavior, fixed navigation key codes, concurrent toggles.

Documentation updated:
- `docs/NATIVE_OSD_CONTROLS.md`
- `docs/API_DISCOVERY.md`
- `docs/REMOTE_FEATURE_REVIEW.md`

### Validation status at handoff

- Unit tests: **104 passed** in GitHub Actions run #232.
- Compile check: passed in run #232.
- Ruff: passed in run #232. The preceding run #231 caught one unused import, corrected in commit `a9e8ff1c1a3b6e4784a6056097e36c61f5f3b03f`.
- Simulator: no live simulator session performed. Code-level compatibility review of `joemacjr92/uc-simulator` `feature-validation` HEAD `36f6fa83b9754796fdee6822407e9db332dfc696` confirms generic Button entity parsing, AVAILABLE/UNAVAILABLE state handling, and UC `push` command construction; this is not a simulator runtime validation.
- Physical Remote: not validated.
- Physical Tesseract: not validated.

Do not describe mocked unit tests as simulator or hardware validation. Next, run the branch CI and resolve any failures before simulator testing. Then verify that the seven entities appear as native Buttons and dispatch the intended actions. Physical Tesseract validation remains a separate, user-directed step.

Do not modify `main`, merge, tag, release, or force-push without explicit user approval.


### Follow-up hardening after the initial implementation commits

- `feature-validation` commit `3cc9dc41b5dc72de3e5a36ed8e8c335d4298960c` adds a connection recheck between the OSD status read and write, rejects non-string navigation action inputs, and formats API error handling.
- `tests-and-docs` commit `0aec3d0a0276f9eccee1c6fc950ec61b43c6f79c` mirrors that updated `device.py`.
- `tests-and-docs` commit `b23090c374cfb962eb847ce6825742d1da90d1ad` makes the fixed-action entity test enforce equal-length mapping.
- `tests-and-docs` commit `5bb6f6a3ef75443ea30e521e2fa26027a03ab17e` verifies a failed device action is returned to the Remote as `SERVER_ERROR`.

The branch workflow file defines push, pull-request, and manual triggers. No workflow run or combined status check was returned for the commits created through the connected GitHub integration. A local clone/test attempt was blocked because the execution environment could not resolve `github.com`. Therefore compile, unit-test, and Ruff execution remain unconfirmed despite the test cases being committed.


## 10. Current project state and release-preparation handoff (2026-12-16)

### Current remote branch heads at this documentation checkpoint

- main: 1ffadab20601b8e50f0f507be9c17634d28f355e — published v0.2.0 baseline, untouched.
- feature-validation: 3cc9dc41b5dc72de3e5a36ed8e8c335d4298960c — 19 commits ahead of main.
- tests-and-docs: updated by the documentation commits recorded in this handoff; contains tests, CI, docs, and runtime mirrors.
- An additional remote branch, tests/expand-unit-coverage, exists at 7e9641a037c2b3d0594c87c49d9e265cd68064e. Inspect its purpose before any cleanup or promotion; do not delete, merge, or reset it by assumption.

Runtime files previously verified byte-identical between feature-validation and tests-and-docs include device.py, driver.py, dtm_button.py, dtm_parser.py, native_button.py, and api_client.py. Re-verify the entire intg_tesseract directory before release promotion.

### Current accepted feature inventory

- Existing playback and HDMI signal sensors.
- Eighteen live picture/tone-mapping Number entities.
- One Aspect Ratio Select for params.aspect_force.
- Three DTM preset recall Buttons.
- Seven native Buttons: OSD, Up, Down, Left, Right, Select, Back.

DTM is implemented and accepted: button names come from GET /api/dtm-presets; stable IDs are slot-based; recall uses GET /api/preset?dtm=<slot>; changed names are picked up after integration reload; no periodic name polling, active-slot Select/sensor, or save/delete controls. The user confirmed the names and recall behavior. HDR10 processing verification is outside the accepted integration scope.

Native OSD/navigation local validation (2026-12-16): the user reports the OSD toggle works correctly. All six navigation buttons work but currently affect the Cube/foreground Android UI rather than the Tesseract OSD. This is consistent with /api/key forwarding Android keys to the foreground app. The user considers it acceptable for now; it is not a release blocker and does not authorize more routing work. OSD toggle uses the user's approved osd 0/1 assumption, a fresh status read, and serialized read/decide/write.

### Current CI evidence

- Tests workflow run #232 at code/test commit a9e8ff1c1a3b6e4784a6056097e36c61f5f3b03f passed compile, all 104 unit tests, and Ruff.
- Subsequent docs-only commits culminated in Tests workflow run #237 at the then-current tests-and-docs head; run #237 succeeded.
- Several earlier incremental runs failed during test development. The final result was corrected; do not imply every run passed.
- User-local OSD/navigation testing is separate from CI. Simulator code-level compatibility review is not a live simulator session.

### Release history and build workflow audit

Published releases: v0.1.0, v0.1.1, and v0.2.0. The v0.2.0 tag points to main commit 1ffadab20601b8e50f0f507be9c17634d28f355e and has the ARM64 archive plus SHA-256 hash. Preserve all existing tags/releases.

The current .github/workflows/build.yml pipeline runs tests, reads the version from driver.json, builds the ARM64 Remote bundle, pushes multi-platform Docker images tagged v<version> and latest, and creates a draft GitHub release.

Audit findings that must be addressed or explicitly accepted before another build:
- It runs automatically on every push to main and also allows manual workflow_dispatch.
- There is no guard requiring a manually selected ref to be main. Dispatching from a feature branch could publish Docker tags including latest and create a release tag pointing at unpromoted code.
- Its test job runs compile and unit tests but not Ruff, unlike the separate Tests workflow.
- It does not explicitly assert driver.json and pyproject.toml versions agree.
- Docker tags are pushed before the draft GitHub release is reviewed; draft status does not protect those tags, especially latest.
- Manual and push-triggered runs may overlap; evaluate concurrency protection.
- Verify the exact selected ref/SHA, version, tag/release existence, archive layout, executable, metadata, and checksum before publication.

A push or merge to main is therefore a release-triggering action, not harmless branch cleanup. The next chat must first propose a guarded release design. These findings do not authorize workflow edits or a build dispatch.

### Release-preparation constraints

GitHub remains authoritative. Do not modify main, merge, rebase divergent histories, create/move/delete tags, publish Docker tags, create/publish releases, or dispatch the build workflow without explicit approval. Never dispatch the current workflow from a feature branch. Do not merge tests-and-docs wholesale without reviewing the full diff and intended release contents. Determine a safe promotion strategy that carries the intended runtime, tests, CI, and documentation without accidentally triggering publication.

See docs/RELEASE_PREPARATION.md for the detailed read-only audit and proposed sequence.


## 10. Post-merge release workflow status — 2026-12-16

The detailed current audit is [docs/POST_MERGE_RELEASE_WORKFLOW_REVIEW.md](POST_MERGE_RELEASE_WORKFLOW_REVIEW.md). Read it before any future release operation.

- PR #15, which redesigned release publication around staged Docker promotion, is merged.
- Current main: `a6cd58a2b50ce743f018dd17a3751f143f444d9a`; merge commit: `d2688351de5452e0e8cf88507d856dce813ed245`.
- Main validation run [#49876926044](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49876926044) passed on the exact main SHA, including package metadata, actionlint, compile, unit tests, and Ruff.
- Published tags/releases are v0.1.0, v0.1.1, v0.2.0, and v0.3.0. The v0.3.0 tag remains at `a4690ebcfcc7356dbc7c5072305d03b24204d2dc`; do not modify it.
- The merged workflow has been statically reviewed. No demonstrated code blocker was found, but no new end-to-end release was run.
- GHCR package-specific tags/digests were not independently verified. A future release audit must inspect GHCR with authenticated read-only registry access before deciding whether to build, resume, or promote.

**Current operating rule:** do not dispatch the release workflow, create/move tags, publish releases, push/promote Docker images, or change `latest` without explicit approval. Do not repeat builds or redesign the workflow without a concrete validation gap or demonstrated defect. GitHub remote state is authoritative.
