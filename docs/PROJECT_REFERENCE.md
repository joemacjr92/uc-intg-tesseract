# Tesseract VP Integration — Project Reference

_Last reviewed: 2026-12-15_

Repository: https://github.com/joemacjr92/uc-intg-tesseract

This is the durable starting point for future Tesseract VP integration work. It supplements the detailed development handoff and architecture/API documents. Where older documents conflict with the current release and branch state recorded here, verify live GitHub state and treat this as the latest project snapshot.

## 1. Project purpose

An Unfolded Circle Remote 2/3 integration for monitoring and adjusting a Tesseract Video Processor over its HTTP API.

Current Remote functionality:
- Playback and processing sensors.
- Separate HDMI input and output signal sensors.
- Eighteen live Number entities for picture/tone-mapping controls.
- One Aspect Ratio Select entity for the processor's forced aspect-ratio override.

Keep this integration's runtime, API evidence, release process, and documentation separate from the Tesseract device firmware/CouchOS project and from the UC simulator.

## 2. Verified repository state (2026-12-15)

### Branch heads

| Branch | Head | Role / current state |
|---|---|---|
| main | 1ffadab20601b8e50f0f507be9c17634d28f355e | Release-ready runtime; v0.2.0 promoted |
| feature-validation | 1ffadab20601b8e50f0f507be9c17634d28f355e | Identical to main at review |
| tests-and-docs | 20388b80862a39e935b34677ba47c0b45559c707 | Tests, CI, API/engineering documentation and tooling |
| tests/expand-unit-coverage | 7e9641a037c2b3d0594c87c49d9e265cd68064e4 | Historical/focused test branch; inspect before use |

The repository was renamed to joemacjr92/uc-intg-tesseract. The older uc-intg-monoprice-tesseract name is obsolete.

### Branch comparisons

- GitHub confirms feature-validation is identical to main (0 ahead / 0 behind).
- tests-and-docs is 13 commits ahead and 0 behind main. Its recorded differences are documentation, test/tooling configuration, and the validation workflow.
- Inspected runtime package files on main and tests-and-docs have matching blob SHAs, including device.py, driver.py, aspect_ratio.py, selector.py, and other core modules. Preserve this byte-identical runtime mirror.
- The old dev/framework-bootstrap branch was a substantially divergent historical implementation. Do not merge, rebase, cherry-pick wholesale, or restore its runtime over the main-based implementation. It was retained as API/behavior discovery reference material only.

Always fetch live refs before acting; these SHAs are a dated checkpoint, not permanent branch guarantees.

## 3. Release status — v0.2.0 published

GitHub shows v0.2.0 published on 2026-12-15:
https://github.com/joemacjr92/uc-intg-tesseract/releases/tag/v0.2.0

The main promotion commit is 1ffadab20601b8e50f0f507be9c17634d28f355e, merging feature/aspect-ratio-select-main-port and promoting the validated Aspect Ratio Select implementation and 0.2.0 version updates.

Both driver.json and pyproject.toml report version 0.2.0. The driver requires Core API 0.22.0 or newer. Earlier v0.1.0 and v0.1.1 releases remain published.

GitHub-reported workflow results:
- Build & Draft Release on the main promotion: run 49599585490, passed.
- Tests on the main promotion: run 49618044527, passed.
- Tests on tests-and-docs head: run 49627116241, passed.

These workflow results do not establish physical hardware coverage. Before any future release, inspect current tags/releases, version metadata, branch heads, workflow behavior, and the exact candidate diff. No release, tag, merge, publication, or deployment without explicit user approval.

## 4. Current user-facing functionality

### Playback sensors

The integration exposes playback/processing information including Source, Playing, HDR Format, Output Mode, runtime Aspect Ratio, Source Resolution, Frame Rate, Dynamic Tone Mapping, ALLM, Paused, and Watching. Playback state is sourced from the device event interface.

### HDMI input/output signal sensors

Input and output signal details are exposed independently, including Input Resolution, Frame Rate, Codec, HDR Format, Colour, and Gamut; and HDMI Output Mode, Output Format, Output Signal, Output Colour, and Output Gamut.

Signal information is refreshed separately from playback event polling. A temporary signal-refresh failure retains the last valid signal snapshot and retries.

### Eighteen Number controls

The Remote exposes eighteen live picture/tone-mapping controls: Brightness, Punch, Highlights, Highlight Colour, Shadows, Depth, Scene Brightness, Mid-tone Scaling, Mid-tone Contrast, Highlight Brightness, Highlight Dimming, White-hot, Clip Guard, Shadow Depth, Shadow Detail, Deep Lift, Auto Black Floor Limit, and Auto Black Floor Speed.

Important contracts:
- Values are read from the processor; do not invent defaults when values are missing or invalid.
- Mid-tone Scaling is presented as 1–5 and converted to/from the API's 0–1 scale; no stops conversion is applied.
- Writes are explicit user commands only. Polling, connection, and entity synchronization must not write settings.
- Each write is limited to the selected parameter.
- Requested values are validated against supported ranges/steps and the current device specification.
- Auto Black Floor on/off is Boolean and is not one of the Number entities.
- Knee is not exposed because captured API evidence does not establish the corresponding curve parameter.

The current README is the user-facing source for precise labels, ranges, and steps.

### Aspect Ratio Select (v0.2.0)

The Select controls the forced aspect-ratio override params.aspect_force, not runtime aspect or aspect_mode.

| Remote option | API value |
|---|---:|
| Auto | 0 |
| 1.78 | 1.78 |
| 1.85 | 1.85 |
| 2.00 | 2.0 |
| 2.20 | 2.2 |
| 2.39 | 2.39 |
| 2.76 | 2.76 |

- Current selection is read from GET /api/status at params.aspect_force.
- A selection writes only aspect_force using POST /api/params.
- The option list is fixed to the observed choices; dynamic discovery is not established.
- Missing, invalid, non-finite, or unrecognized values remain unknown/empty rather than being mapped to a guessed option.
- Floating-point readback matching uses the restored abs_tol=1e-6 tolerance.

### Preset/Profile functionality is not exposed

The repository contains internal profile/preset parsing and selector code, but profile selection is not registered as a Remote entity in the current release. The live write contract remains unresolved.

The API reference describes two distinct operations:
- POST /api/presets to load an existing saved preset.
- POST /api/profiles to assign a preset to a source-category mapping.

Previous query-string experiments returned HTTP 200 with an application-level error asking for a preset name. A demo handler using form fields is not proof of live firmware behavior. There is no confirmed successful live write response or verified state convergence for these operations. Do not expose controls or attempt live writes until the request format, response, and resulting state are verified on the physical processor.

## 5. Runtime architecture and API cadence

See docs/ARCHITECTURE.md for the source map, API.md for endpoint/request details, and docs/API_DISCOVERY.md for captured response evidence.

Current architectural contracts:
- TesseractApiClient owns one aiohttp session and serializes HTTP requests because the processor handles one request at a time.
- TesseractDevice coordinates lifecycle, state acquisition, polling, and entity publication.
- Parsers normalize/validate payloads; entities consume parsed state rather than interpreting raw API responses.
- Playback, signal, and control snapshots remain separate.
- Playback events: GET /api/events?since=<cursor>, every 2 seconds.
- Input/output signal snapshots: GET /api/info, every 30 seconds.
- Number-control values/limits and aspect-ratio override: GET /api/status, every 60 seconds.
- A failed refresh retains the last valid snapshot where specified.
- All API access remains serialized through the shared client.

Never issue live-device POST writes as part of automated implementation/tests. Verify writes during user-controlled physical validation.

## 6. Development and branch policy

GitHub remote state is authoritative ("remote is king").

| Branch | Responsibility | Rules |
|---|---|---|
| main | Release-ready runtime | Do not change, merge into, tag, or release without explicit approval. |
| feature-validation | Runtime implementation and validation | Implement runtime changes here first, after verifying current head. |
| tests-and-docs | Tests, fixtures, CI, development tooling, API/engineering docs, handoff | Runtime files must remain byte-for-byte identical to feature-validation. |
| Historical feature branches | Reference only unless explicitly reactivated | Inspect diffs; do not assume they are current or safe to merge. |

Runtime change workflow:
1. Inspect remote heads and compare feature-validation with main and tests-and-docs.
2. Implement runtime changes on feature-validation.
3. Add/update tests, docs, and CI on tests-and-docs.
4. Mirror exact runtime file contents to tests-and-docs; verify runtime paths are byte-identical.
5. Run targeted tests, full unit suite, compile checks, and Ruff as configured.
6. Record exact commit SHA and evidence level.
7. Do not merge to main, tag, publish, deploy, force-push, delete branches, or rewrite history without explicit approval.

Keep this repository separate from the HTP-1 integration, Symphony VP integration, UC simulator, and Tesseract device firmware/CouchOS work.

## 7. Validation model and current evidence

Keep these evidence levels separate:
- Unit tests / CI: isolated and mocked behavior.
- Simulator: UC entity/command behavior in the simulator.
- Physical Remote: entity registration and UI behavior on actual Remote hardware.
- Live Tesseract: actual device API read/write behavior and state convergence.

At the reviewed commit:
- Tests workflow on main promotion passed.
- Build & Draft Release workflow on main promotion passed.
- Tests workflow on tests-and-docs head passed.
- The Aspect Ratio Select was physically observed to advertise on the Remote. An initial selector command failure returned a UC-side 404 ("no configured entity found") after an IP change; it did not reach the Tesseract API. A clean restart of the relevant components restored operation, as reported by the user.
- The root cause of that stale entity-registration incident is unknown. Do not claim it was definitively fixed in code or add speculative workarounds.
- The user reported operation restored after restart, but the handoff still lists fresh physical checks of initial readback, write/update, and subsequent refresh convergence as outstanding at the recorded checkpoint. Confirm whether those checks have since been completed before relying on them.
- Simulator and unit tests alone do not prove live Tesseract writes.

## 8. Current known limitations and next investigations

1. Preset/Profile: establish the live form/body contract, success/failure responses, preset enumeration, active selection reporting, and state convergence on the physical processor before designing Remote entities.
2. Aspect Ratio physical regression closure: confirm initial readback after restart and that changing a selection updates the processor and survives the next normal status refresh. Record exactly which options were physically checked.
3. Event resilience: verify event cursor retention, gap handling, and reconnect recovery against real transitions where evidence remains incomplete.
4. Signal/playback edge cases: capture /api/info, /api/status, and /api/events across HDR10, Dolby Vision, paused, and no-playback conditions as needed for a specific agreed feature.
5. Documentation freshness: some user-facing installation examples in README still contain v0.1.1-specific archive/tag examples even though v0.2.0 is published. Review and update those references on the appropriate documentation branch when explicitly taking on README maintenance; do not silently expand a runtime task.
6. Defer broad CEC, image-analysis, backup, and unrelated API exploration unless the user requests a concrete feature.

No live device write or feature implementation is authorized merely by this reference.

## 9. Documentation map

- README.md — user-facing functionality, setup, installation, troubleshooting.
- docs/DEVELOPMENT_HANDOFF.md — branch rules, detailed validation and historical decisions.
- docs/ARCHITECTURE.md — runtime component boundaries and polling behavior.
- docs/API_DISCOVERY.md — captured observations and response structures.
- API.md — endpoint/request reference.
- docs/ASPECT_RATIO_MAIN_PORT.md — feature port plan, regression investigation, restart recovery and v0.2.0 handoff.
- CONTRIBUTING.md — development guidelines.

When documents disagree with current runtime or tests, identify the discrepancy and inspect source/API evidence; do not silently choose an interpretation. This project reference is the dated high-level map, not a replacement for detailed source records.

## 10. New-chat startup prompt

> We are continuing development of the Unfolded Circle Tesseract VP integration in https://github.com/joemacjr92/uc-intg-tesseract.
>
> First read docs/PROJECT_REFERENCE.md and docs/DEVELOPMENT_HANDOFF.md on tests-and-docs. Then inspect live GitHub branch heads, current source, relevant API discovery notes, and workflow results. GitHub remote state is authoritative; do not assume local checkout state or rely on stale SHAs.
>
> Current reviewed release is v0.2.0. main and feature-validation were identical at the last checkpoint; tests-and-docs contains tests/docs/tooling and must keep runtime files byte-identical to feature-validation. Runtime work belongs on feature-validation; tests, CI, docs, and handoff belong on tests-and-docs.
>
> Do not change main, merge, tag, publish, deploy, force-push, delete branches, or rewrite history without my explicit approval. Do not merge the historical dev/framework-bootstrap branch wholesale. Keep Tesseract integration work separate from HTP-1, Symphony VP, UC simulator, and CouchOS projects.
>
> Distinguish unit/CI, simulator, physical Remote, and live Tesseract evidence. Do not invent API behavior or defaults. Do not perform live-device POST writes during automated tests. Before implementation, explain the exact scope and branch/base and preserve unrelated work.


## 11. DTM preset buttons — accepted behavior (2026-12-15)

The integration exposes exactly three momentary DTM preset recall buttons:
- Display names are taken directly from `GET /api/dtm-presets`.
- Stable entity IDs remain slot-based: `dtm_preset_1`, `dtm_preset_2`, and `dtm_preset_3`.
- Pressing each button recalls its numeric slot using `GET /api/preset?dtm=<slot>`.
- The user confirmed the names are API-derived and pressing the buttons changes the preset on the Tesseract device.
- If a preset is renamed in the Tesseract UI, the displayed name refreshes after the integration is reloaded. This is accepted; no periodic refresh is planned.
- Physical Remote validation and HDR10 playback validation are explicitly not required.

See `docs/REMOTE_FEATURE_REVIEW.md` Section 10 for the next API feature candidates. No new feature is approved for implementation yet.
