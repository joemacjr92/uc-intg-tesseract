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
- [ ] Validate runtime startup against a Remote or UC simulator.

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

- [ ] Agree on normalized state model.
- [ ] Agree on monitoring entities.
- [ ] Agree on control entities and exact command semantics.
- [ ] Implement event-driven state updates and controlled refresh.
- [ ] Implement commands with state-convergence verification.
- [ ] Add mock HTTP integration tests.
- [ ] Validate with a real Tesseract and the Unfolded Circle simulator.
- [ ] Complete documentation and packaging.
