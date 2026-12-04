# Development guidelines

## Before implementing API behavior

1. Read the supplied API.md.
2. Capture actual responses from the target Tesseract.
3. Compare documented schemas with real responses.
4. Record confirmed fields, types, accepted values, and limits.
5. Agree on the state model and entity mapping before implementing them.

Do not infer undocumented response fields, enum values, numeric ranges, defaults, or command semantics.

## Engineering rules

- Keep all device I/O behind the shared API client.
- Serialize HTTP requests; the Tesseract API is documented as handling one request at a time.
- Treat device responses as untrusted input and validate their shape before updating state.
- A successful HTTP write is not proof that the device applied the requested setting. Confirm convergence from subsequent device state.
- Keep transport, state parsing, event processing, device lifecycle, and Unfolded Circle entities separate.
- Prefer focused modules and avoid abstractions that do not solve a demonstrated problem.
- Add regression tests with every behavior change.
- Do not add Tesseract-specific behavior based only on assumptions or mock-only examples.

## Validation

    pytest
    ruff check .

Real-device validation and Unfolded Circle Remote validation are separate test stages and must be recorded as such.
