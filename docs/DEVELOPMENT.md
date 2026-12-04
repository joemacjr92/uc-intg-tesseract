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
- [ ] Design and implement selected tone-mapping diagnostics from /api/status.
- [x] Agree on and implement a single Load Profile select using saved names from GET /api/presets.
- [x] Load a selected profile with POST /api/presets (action=load, name=...); no writes occur during connection or synchronization.
- [ ] Validate Load Profile selection against the live processor and UC simulator.
- [x] Add unit tests for API transport, setup probe, state parsing, event parsing, and device lifecycle.
- [x] Validate the initial sensor flow with a real Tesseract and the UC simulator.
- [ ] Complete broader hardware-state validation, documentation, and packaging.
