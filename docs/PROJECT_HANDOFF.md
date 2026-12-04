# Project handoff — Tesseract Video Processor Unfolded Circle integration

**Last updated:** 2026-12-04  
**Repository:** https://github.com/joemacjr92/uc-intg-tesseract  
**Active branch:** `dev/framework-bootstrap`  
**Current scope:** read-only monitoring; no Tesseract settings writes or controls.

## 1. Project goal and boundaries

Build an integration for the **Unfolded Circle Remote** to monitor and, in later explicitly approved phases, control a Tesseract Video Processor.

This is an **Unfolded Circle integration project**. Do not mix in CouchOS repositories, code, packaging, or assumptions. The relevant reference repositories are:

- [Monoprice HTP-1 UC integration](https://github.com/joemacjr92/uc-intg-monoprice-htp1) — primary reference for UC driver architecture, device/state ownership, entity boundaries, and tests.
- [Fire TV UC integration](https://github.com/mase1981/uc-intg-firetv) — reference for HTTP client and connection lifecycle patterns.
- [UC simulator](https://github.com/joemacjr92/uc-simulator) — general Unfolded Circle simulator for integration/entity testing.

Do not use CouchOS repositories as examples for this work.

## 2. Current repository state

- Local project path: `C:\Users\josep\Projects\uc-intg-tesseract`
- Active development branch: `dev/framework-bootstrap`
- `main` remains the project baseline; active work belongs on `dev/*`.
- Phase 2 sensor implementation commit: `3c65e18d33690e1fa2a1c020602df4e390e23feb` (22 sensors, lifecycle integration, and tests).
- Initial-state synchronization fix and regression test commits:
  - `bf1c00a98d6b20492d48a84b605d63f135f93b76` — publish initial state after the framework's CONNECTED event.
  - `dc30b5361df1049e462091444d7d6dbdeb72b2ef` — test initial sensor synchronization and reconnect.
- Do not publish upstream, merge, release, or deploy without explicit review and approval.

## 3. Completed foundation

The repository now contains:

- Python package and dependency metadata.
- Unfolded Circle driver metadata and startup entry point.
- Setup flow with a connectivity probe using `GET /api/info`.
- Configuration and response-validation primitives.
- Shared asynchronous HTTP client with one session and serialized requests.
- Device connection/disconnection lifecycle.
- Typed state and response parsers.
- Event response parser and cursor/gap validation.
- Sensor entity factory and registration.
- Unit tests and lint configuration/CI.

Important module boundaries:

- `api_client.py`: serialized HTTP transport; it does not interpret endpoint-specific schemas.
- `device.py`: owns the API client, connection lifecycle, event cursor, polling, and current state.
- `events.py`: validates event batches, event IDs, cursor, and gaps.
- `state.py` / `state_parser.py`: typed playback state and validation.
- `sensor.py`: UC read-only sensor entities and state synchronization.
- `driver.py`: UC driver/entity registration.
- `probe.py` and `setup_flow.py`: setup-time device connectivity check and configuration.

## 4. Phase 1 — event-driven playback sensors

**Status: implemented and exercised with the UC simulator.**

Eleven read-only sensors are registered:

1. Source application (`source`)
2. Playing (`playing`)
3. HDR format (`hdr`)
4. Output mode (`output`)
5. Aspect ratio (`aspect`)
6. Source resolution (`res`)
7. Frame rate (`fps`, unit `fps`)
8. Dynamic tone mapping (`dtm`)
9. ALLM (`allm`)
10. Paused (`paused`)
11. Watching (`watching`)

### Polling and state behavior

- The device verifies connectivity through `/api/info` during connection.
- Initial playback state is loaded from `/api/events?since=0`.
- Incremental event polling runs every **2 seconds** using the returned event cursor.
- The API retains the most recent 64 events and also returns a complete current-state snapshot.
- If event history has a gap, the integration recovers from the complete state snapshot in that response.
- On a polling failure, cached state is cleared and entities are notified; stale values should not continue to be presented as current.
- The shared HTTP client serializes requests because the processor handles one request at a time. Keep polling conservative.

### Simulator validation

- UC simulator connected to the integration successfully.
- Driver/API handshake and entity registration completed.
- Setup successfully probed the configured Tesseract at `10.0.0.21:8090` and saved the device configuration.
- Simulator logs confirmed all 11 sensor entities were advertised, subscribed to, and returned by state queries.
- The initial blank simulator display was traced to a shared simulator UI redraw/layout issue, not the Tesseract API or sensor registration. The same symptom was observed with HTP-1 sensors.
- The simulator window-sizing issue was adjusted in the separate `uc-simulator` repository. The latest natural-sizing change worked well enough to proceed, but the window still does not size perfectly to its contents. **Defer further simulator UI work**; it is not a Tesseract integration defect.

## 5. Phase 2 — input/output signal monitoring

**Status: implemented; live sensor values confirmed; fresh-start synchronization fix awaiting simulator validation.**

The signal model must keep input and output separate. The live capture showed a 1280×720 SDR BT.709 input while the output was 3840×2160 SDR BT.2020 with BT.709 gamut. Combining them into one generic signal entity would lose important information.

The implementation registers 11 additional read-only sensors from `/api/info`:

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
- Initial `/api/info` state is loaded during connection.
- Signal information refreshes every **30 seconds**; event polling remains at **2 seconds**.
- Both endpoints share the serialized HTTP client; requests cannot overlap.
- A failed `/api/info` refresh logs a warning and retains the last signal snapshot. It does not invalidate playback state.
- Missing/null signal fields display as unknown; disconnected devices report unavailable.
- User confirmed all 22 sensors work and show live values after reconnecting the driver in the simulator. That manual reconnect exposed a missing initial state notification.

**Total: 22 sensors** (11 playback + 11 signal).

### Initial entity synchronization

The pinned `ucapi-framework==1.10.0` source confirms the lifecycle:

1. `PollingDevice.connect()` calls `establish_connection()`.
2. It then starts its polling task.
3. Only after the task is active does it emit `DeviceEvents.CONNECTED`.
4. The framework's `on_device_connected()` deliberately skips entities that override `sync_state()` (the coordinator pattern), expecting the device to call `push_update()`.

Tesseract had loaded both initial snapshots in `establish_connection()` but did not publish an update after the framework marked it connected. A `push_update()` from inside `establish_connection()` would be too early because `is_connected` is still false.

The fix registers a synchronous `DeviceEvents.CONNECTED` listener in `TesseractDevice`. It publishes one update after the polling task is active, allowing subscribed playback and signal sensors to synchronize with valid initial state. It adds no API requests and does not change either polling interval. Regression coverage exercises initial signal sensor synchronization and reconnect.

**Next:** pull the latest branch, run CI/local tests, then restart the driver in the UC simulator without manually disconnecting/reconnecting it. Confirm all 22 sensors show values on the first connection. Do not mark fresh-start simulator validation complete until this passes.

## 6. Later phases / deferred scope

- Selected read-only tone-mapping diagnostics from `GET /api/status`.
- Additional HDMI input details from `GET /api/hdmi`, if useful and not redundant with `/api/info`.
- Consider controls only after agreeing on the exact UC entity model, enum labels, limits, write semantics, and state-convergence behavior.
- No settings POST operations are currently implemented or authorized by this handoff.
- CEC, scenes, rules, presets, profiles, webhooks, and other API families are documented/discovered but not part of the current implementation scope. Do not expand into them without a concrete use case and explicit prioritization.

## 7. Tesseract API and live-device facts

- Live test processor: `10.0.0.21`, API port `8090`.
- Base URL: `http://10.0.0.21:8090`.
- Plain HTTP; no API login was observed.
- `GET` reads; `POST` changes settings or performs actions.
- The processor handles one request at a time; avoid aggressive polling.
- `GET /api/info`: input/output signal information.
- `GET /api/events?since=N`: current playback state plus incremental events.
- `GET /api/status`: tone-mapping diagnostics, current parameters, limits, defaults, and other runtime data.
- `GET /api/hdmi`: HDMI input status.
- `out_gamut` is not an event. It must be read from an appropriate snapshot endpoint such as `/api/info` or `/api/status`; do not model it as an event-triggered field.

The user has already confirmed the API endpoint connectivity works. Do not ask them to re-prove basic `/api/info`, `/api/status`, or `/api/events` connectivity.

## 8. Important source documents

- [Tesseract API reference](../API.md) — endpoint contracts and documented behavior.
- [Live API discovery](API_DISCOVERY.md) — real-device response observations, including `/api/info`, `/api/status`, `/api/hdmi`, events, and other discovered endpoints.
- [Architecture](ARCHITECTURE.md) — component boundaries.
- [Development roadmap](DEVELOPMENT.md) — completed and outstanding milestones.

The API reference and discovery notes are complementary: use the API reference for documented contracts and the discovery notes for observed response shapes. Do not silently treat a captured value as a recommended setting or a stable enum definition.

## 9. Working preferences and guardrails

- Work one step at a time; make a concise proposal or action and wait for the user's result when appropriate.
- User works in VS Code on Windows/PowerShell; prefer that workflow when local actions are needed.
- Check the actual GitHub branch and code before assuming local or remote state.
- Do not ask the user to repeat tests or endpoint checks already established.
- Keep CouchOS and Unfolded Circle work completely separate.
- No Tesseract settings changes, POST writes, upstream publication, merge, release, or deployment without explicit approval.
- Preserve rollback and keep changes reviewable.
- Update this handoff and the development roadmap before major context switches.

## 10. Immediate next action

Pull the latest `dev/framework-bootstrap` commits, run tests/CI, and validate fresh-start synchronization in the UC simulator. The expected result is that all 22 sensors display their current values without a manual driver reconnect.
