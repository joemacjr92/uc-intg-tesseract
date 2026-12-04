# Development roadmap

## Framework foundation

- [x] Initialize repository and development branch.
- [x] Add Python package and dependency metadata.
- [x] Add shared serialized HTTP transport.
- [x] Add baseline configuration and response-validation primitives.
- [x] Add unit-test and lint configuration.
- [x] Add CI workflow.
- [x] Add Unfolded Circle driver metadata and startup entry point.
- [x] Add setup flow with a documented /api/info connectivity probe.
- [x] Add minimal device connection lifecycle.
- [x] Validate runtime startup and setup against the UC simulator.

## API validation

- [x] Capture /api/info, /api/status, /api/hdmi, and documented collections.
- [x] Capture an initial /api/events response and representative event payloads.
- [x] Record the first live device's status shape, current parameters, limits, and defaults.
- [ ] Capture /api/info, /api/status, and /api/events during HDR10, Dolby Vision, paused, and no-playback states.
- [ ] Verify event cursor behavior, retention, and recovery under real transitions/disconnection.
- [ ] Determine enum labels and semantics for settings considered for control entities.
- [x] Record presets, profiles, scenes, rules, health, and app-list responses.
- [x] Record CEC response structure; defer CEC implementation/discovery unless a concrete use case requires it.

## Integration behavior

- [x] Define the initial typed playback state model and parser.
- [x] Define the initial read-only monitoring entities (11 playback sensors).
- [x] Implement event polling, cursor tracking, event-gap recovery from the returned state snapshot, and fail-closed stale-state handling.
- [x] Define separate typed input/output signal state and parser from /api/info.
- [x] Register six input and five output signal sensors.
- [x] Load initial signal state and refresh independently every 30 seconds.
- [x] Retain last-known signal state on /api/info refresh failure without invalidating playback state.
- [x] Publish the initial coordinator state after PollingDevice emits CONNECTED; cover initial sensor synchronization and reconnect in tests.
- [x] Validate all 22 sensors and live signal values in the UC simulator from a fresh driver start without manually reconnecting.
- [x] Implement Load Profile selector code using saved names from GET /api/presets (retained but not registered with the Remote).
- [ ] Resolve and validate the Load Profile POST command against the live processor; current query-string attempt returned an API-level "give the preset a name" error. The selector remains hidden from the Remote until this is resolved.
- [x] Add six tone-mapping Number entities for Brightness, Punch, Highlights, Highlight Colour, Shadows, and Depth.
- [x] Read Number entity values and API limits from GET /api/status; refresh every 60 seconds without coupling failures to playback monitoring.
- [x] Write an individual parameter through POST /api/params only after an explicit Number entity command.
- [x] Present Depth on the API's native 0..5 scale, with 2.5 as its midpoint.
- [x] Validate all six Number entities in the UC simulator, including initial values, 1.0 increments for the first five controls, 0.5 increments for Depth, and successful adjustment commands.
- [ ] User-controlled hardware validation of a selected Number control on the live Tesseract.
- [ ] Validate Load Profile selection in the UC simulator and against the live processor.
- [x] Add unit tests for API transport, setup probe, state parsing, event parsing, device lifecycle, Number entity parsing and command behavior.
- [ ] Complete broader hardware-state validation, documentation, and packaging.

## Current entity scope

- 11 playback sensors.
- 11 input/output signal sensors.
- No Load Profile select is currently exposed to the Remote; selector implementation and tests remain in the codebase.
- 6 tone-mapping Number entities.

Do not expand into additional tone-mapping diagnostics, HDMI controls, CEC, scenes, rules, webhooks, or other API families without a concrete use case and explicit prioritization.
