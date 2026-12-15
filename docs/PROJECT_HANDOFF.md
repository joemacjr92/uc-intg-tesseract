# Project handoff — Tesseract Video Processor Unfolded Circle integration

**Last updated:** 2026-12-04  
**Repository:** https://github.com/joemacjr92/uc-intg-tesseract  
**Active branch:** \`dev/framework-bootstrap\`  
**Current Remote scope:** 22 read-only sensors, six tone-mapping Number entities, and the Aspect Ratio Select. Load Profile selector code remains in the repository but is not exposed to the Remote.

## 1. Project goal and boundaries

Build an integration for the **Unfolded Circle Remote** to monitor and control a Tesseract Video Processor.

This is an **Unfolded Circle integration project**. Do not mix in CouchOS repositories, code, packaging, or assumptions. The relevant reference repositories are:

- [Monoprice HTP-1 UC integration](https://github.com/joemacjr92/uc-intg-monoprice-htp1) — primary reference for UC driver architecture, device/state ownership, entity boundaries, and Number entities.
- [Fire TV UC integration](https://github.com/mase1981/uc-intg-firetv) — reference for HTTP client and connection lifecycle patterns.
- [UC simulator](https://github.com/joemacjr92/uc-simulator) — general Unfolded Circle simulator for integration/entity testing.

Do not use CouchOS repositories as examples for this work.

## 2. Current repository state

- Local project path: \`C:\Users\josep\Projects\uc-intg-tesseract\`
- Active development branch: \`dev/framework-bootstrap\`
- \`main\` remains the project baseline; active work belongs on \`dev/*\`.
- Active branch: \`dev/framework-bootstrap\`; the Number entity implementation and validation refinements are committed.
- CI is passing, and the user has confirmed simulator validation is complete.
- Do not publish upstream, merge, release, or deploy without explicit review and approval.

## 3. Completed foundation

The repository contains:

- Python package and dependency metadata.
- Unfolded Circle driver metadata and startup entry point.
- Setup flow with a connectivity probe using \`GET /api/info\`.
- Configuration and response-validation primitives.
- Shared asynchronous HTTP client with one session and serialized requests.
- Device connection/disconnection lifecycle.
- Typed state and response parsers.
- Event response parser/cursor/gap validation.
- Sensor, select, and number entity factories.
- Unit tests and lint configuration/CI.

Important module boundaries:

- \`api_client.py\`: serialized HTTP transport; it does not interpret endpoint-specific schemas.
- \`device.py\`: owns the API client, connection lifecycle, event cursor, polling, signal snapshot, saved profiles, and tone-mapping number state.
- \`events.py\`: validates event batches, event IDs, cursor, and gaps.
- \`state.py\` / \`state_parser.py\`: typed playback state and validation.
- \`signal_state.py\` / \`signal_parser.py\`: typed input/output signal state and validation.
- \`number_specs.py\` / \`number_parser.py\`: user-facing tone-control definitions and parsing of live values/ranges.
- \`sensor.py\`: UC read-only sensor entities and state synchronization.
- \`selector.py\`: retained saved-profile select entity implementation; deliberately not registered with the Remote.
- \`number.py\`: UC tone-mapping Number entities and explicit command validation.
- \`driver.py\`: UC driver/entity registration.
- \`probe.py\` and \`setup_flow.py\`: setup-time device connectivity check and configuration.

## 4. Phase 1 — event-driven playback sensors

**Status: implemented and exercised with the UC simulator.**

Eleven read-only sensors are registered:

1. Source application (\`source\`)
2. Playing (\`playing\`)
3. HDR format (\`hdr\`)
4. Output mode (\`output\`)
5. Aspect ratio (\`aspect\`)
6. Source resolution (\`res\`)
7. Frame rate (\`fps\`, unit \`fps\`)
8. Dynamic tone mapping (\`dtm\`)
9. ALLM (\`allm\`)
10. Paused (\`paused\`)
11. Watching (\`watching\`)

### Polling and state behavior

- The device verifies connectivity through \`/api/info\` during connection.
- Initial playback state is loaded from \`/api/events?since=0\`.
- Incremental event polling runs every **2 seconds** using the returned event cursor.
- The API retains the most recent 64 events and also returns a complete current-state snapshot.
- If event history has a gap, the integration recovers from the complete state snapshot in that response.
- On a polling failure, cached state is cleared and entities are notified; stale values should not continue to be presented as current.
- The shared HTTP client serializes requests because the processor handles one request at a time. Keep polling conservative.

### Simulator validation

- UC simulator connected to the integration successfully.
- Driver/API handshake and entity registration completed.
- Setup successfully probed the configured Tesseract at \`10.0.0.21:8090\` and saved the device configuration.
- Simulator logs confirmed all 11 sensor entities were advertised, subscribed to, and returned by state queries.
- The initial blank simulator display was traced to a shared simulator UI redraw/layout issue, not the Tesseract API or sensor registration. The same symptom was observed with HTP-1 sensors.
- The simulator window-sizing issue was adjusted in the separate \`uc-simulator\` repository. Defer further simulator UI work; it is not a Tesseract integration defect.

## 5. Phase 2 — input/output signal monitoring

**Status: implemented; live signal values and fresh-start synchronization confirmed in the simulator.**

The signal model keeps input and output separate. The live capture showed a 1280×720 SDR BT.709 input while the output was 3840×2160 SDR BT.2020 with BT.709 gamut. Combining them into one generic signal entity would lose important information.

The implementation registers 11 additional read-only sensors from \`/api/info\`:

| Input sensors | Output sensors |
|---|---|
| Input Resolution | HDMI Output Mode |
| Input Frame Rate | Output Format |
| Input Codec | Output Signal |
| Input HDR Format | Output Colour |
| Input Colour | Output Gamut |
| Input Gamut | |

The existing playback sensor named **Output Mode** remains unchanged. The new API-derived sensor is named **HDMI Output Mode** to distinguish its source and avoid a duplicate display name.

- Separate typed input/output signal state and parser are implemented with fixture-based tests.
- Initial \`/api/info\` state is loaded during connection.
- Signal information refreshes every **30 seconds**; event polling remains at **2 seconds**.
- Both endpoints share the serialized HTTP client; requests cannot overlap.
- A failed \`/api/info\` refresh logs a warning and retains the last signal snapshot. It does not invalidate playback state.
- Missing/null signal fields display as unknown; disconnected devices report unavailable.
- User confirmed all 22 sensors work and show live values after reconnecting the driver in the simulator. A fresh-start synchronization fix now publishes initial state after the framework's CONNECTED event.

## 6. Phase 3 — Load Profile select

**Status: selector implementation retained but hidden from the Remote; live command remains unresolved.**

The Load Profile selector implementation remains in \`selector.py\`, with its supporting device and parser code, but the driver no longer registers it as a Remote entity. It is therefore not visible or usable on the Remote. The code is retained so the unresolved API behavior can be revisited without reconstructing the feature.

- Profile names are refreshed on connection; a failed preset-list request does not take the monitoring device offline.
- No POST occurs during entity creation, state synchronization, or connection.
- Source-category profile assignments (\`game\`, \`hdmi\`, \`film\`, \`video\`, \`sdr\`) are intentionally excluded; they are setup configuration rather than a Remote-use control.
- Individual preset parameters are not exposed.

### Known live-device issue

The user tested selecting Profile 1 and Profile 2 before the selector was hidden. The command reached the handler and received HTTP 200, but the API response was \`{"ok":false,"error":"give the preset a name"}\`. The current code sends \`action\` and \`name\` in the query string. The official demo API handler inspected in \`Javbomb/tesseract-vp\` reads these fields from a form body, but that demo is not proof of the live firmware implementation. The command contract remains unresolved. The selector is intentionally not exposed until that issue is resolved.

## 7. Phase 4 — tone-mapping Number entities

**Status: implemented; CI passing; all six Number entities validated in the UC simulator.**

Six slider-style Number entities are registered:

| Remote entity | API parameter | API range | Remote range |
|---|---|---:|---:|
| Brightness | \`bright_adj\` | -5 to 5 | -5 to 5 |
| Punch | \`punch_adj\` | -5 to 5 | -5 to 5 |
| Highlights | \`hl_adj\` | -5 to 5 | -5 to 5 |
| Highlight Colour | \`colour_adj\` | -5 to 5 | -5 to 5 |
| Shadows | \`shadow_adj\` | -5 to 5 | -5 to 5 |
| Depth | \`depth_adj\` | 0 to 5 | 0 to 5 |

The first five controls use 1.0 increments; Depth uses 0.5 increments. All values are read from the current params in GET /api/status and displayed directly on the Remote. Depth uses the API's native 0..5 scale, with 2.5 as its midpoint.

### State and command behavior

- Initial current values and limits are read from \`GET /api/status\` during connection.
- Status refresh runs every **60 seconds**, not on the two-second event poll cadence.
- A failed status refresh retains the last valid number values and does not invalidate playback or signal monitoring.
- The UC framework's Number entity min/max/step/display options are static constructor options. They use the ranges observed in the live API discovery. The live API limits are also parsed and used to validate writes.
- Slider writes send only the selected API parameter through \`POST /api/params\` using a form body.
- Increment/decrement commands refresh current status first, then calculate from the latest value before writing.
- Local number state is updated only after a successful API response; an API-level \`ok:false\` is treated as a failure.
- Connection, polling, and entity synchronization never write settings. Writes occur only after an explicit Number entity command.
- Automated tests use a fake API client. They must never issue POST requests to the live Tesseract.

### Validation

**Completed in the UC simulator:**

- All six Number entities appear.
- Initial values are populated from the current `/api/status` values; Depth is displayed on its native 0..5 scale (2.5 at its midpoint).
- Brightness, Punch, Highlights, Highlight Colour, and Shadows use 1.0 increments; Depth uses 0.5 increments.
- The user confirmed the adjustments work.
- CI passes on Python 3.11, 3.12, and 3.13, including Ruff.

**Still outstanding:**

- User-controlled hardware validation of a selected Number control on the live Tesseract. Do not send live setting writes without the user's explicit approval.

## 8. Tesseract API and live-device facts

- Live test processor: \`10.0.0.21\`, API port \`8090\`.
- Base URL: \`http://10.0.0.21:8090\`.
- Plain HTTP; no API login was observed.
- \`GET\` reads; \`POST\` changes settings or performs actions.
- The processor handles one request at a time; avoid aggressive polling.
- \`GET /api/info\`: input/output signal information.
- \`GET /api/events?since=N\`: current playback state plus incremental events.
- \`GET /api/status\`: tone-mapping diagnostics, current parameters, limits, defaults, and other runtime data.
- \`POST /api/params\`: changes selected settings; documented to accept form body or query parameters. Number controls use form body.
- \`GET /api/presets\`: saved preset names.
- \`POST /api/presets\`: save/load/delete saved presets; exact live behavior still under investigation.
- \`GET /api/hdmi\`: HDMI input status.
- \`out_gamut\` is not an event. It must be read from an appropriate snapshot endpoint such as \`/api/info\` or \`/api/status\`; do not model it as an event-triggered field.

The user has already confirmed basic \`/api/info\`, \`/api/status\`, and \`/api/events\` connectivity. Do not ask them to re-prove these endpoints.

## 9. Important source documents

- [Tesseract API reference](../API.md) — endpoint contracts and documented behavior.
- [Live API discovery](API_DISCOVERY.md) — real-device response observations, including \`/api/info\`, \`/api/status\`, \`/api/hdmi\`, events, and other discovered endpoints.
- [Architecture](ARCHITECTURE.md) — component boundaries.
- [Development roadmap](DEVELOPMENT.md) — completed and outstanding milestones.

The API reference and discovery notes are complementary: use the API reference for documented contracts and the discovery notes for observed response shapes. Do not silently treat a captured value as a recommended setting or a stable enum definition.

## 10. Working preferences and guardrails

- Work one step at a time; make a concise proposal or action and wait for the user's result when appropriate.
- User works in VS Code on Windows/PowerShell; prefer that workflow when local actions are needed.
- Check the actual GitHub branch and code before assuming local or remote state.
- Do not ask the user to repeat tests or endpoint checks already established.
- Keep CouchOS and Unfolded Circle work completely separate.
- No Tesseract settings changes, live POST writes, upstream publication, merge, release, or deployment without explicit approval.
- Preserve rollback and keep changes reviewable.
- Update this handoff and the development roadmap before major context switches.

## 11. Immediate next action

The Load Profile selector has been removed from Remote entity registration while its implementation and tests remain intact. The six Number entities are implemented, CI-verified, and validated by the user in the UC simulator. Keep the unresolved Load Profile API behavior tracked separately; do not conflate it with Number entity work.
