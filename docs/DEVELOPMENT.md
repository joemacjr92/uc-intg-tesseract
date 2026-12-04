# Development roadmap

## Framework bootstrap

- [x] Initialize repository and development branch.
- [x] Add Python package and dependency metadata.
- [x] Add shared serialized HTTP transport.
- [x] Add baseline configuration and response-validation primitives.
- [x] Add unit-test and lint configuration.
- [ ] Add the Unfolded Circle driver and setup flow.
- [ ] Add device lifecycle and event coordinator after API capture.

## API validation

- [ ] Capture /api/info, /api/status, /api/hdmi, and documented collections.
- [ ] Capture events while content is active.
- [ ] Compare HDR, SDR, and disconnected states.
- [ ] Verify event cursor behavior, retention, and recovery.
- [ ] Record confirmed values, optional fields, and numeric limits.

## Integration behavior

- [ ] Agree on normalized state model.
- [ ] Agree on monitoring entities.
- [ ] Agree on control entities and exact command semantics.
- [ ] Implement event-driven state updates and controlled refresh.
- [ ] Implement commands with state-convergence verification.
- [ ] Add mock HTTP integration tests.
- [ ] Validate with a real Tesseract and the Unfolded Circle simulator.
- [ ] Complete documentation and packaging.
