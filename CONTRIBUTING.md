# Development guidelines

## Before implementing API behavior

1. Read [API.md](API.md) for the documented endpoint contract.
2. Read [docs/API_DISCOVERY.md](docs/API_DISCOVERY.md) for observed live response shapes and known limitations.
3. Capture actual responses from the target Tesseract when the existing evidence is insufficient or firmware may have changed.
4. Compare documented schemas with real responses.
5. Record confirmed fields, types, accepted values, and limits.
6. Agree on state ownership and Remote entity mapping before implementation.

Do not infer undocumented response fields, enum values, numeric ranges, defaults, or command semantics. In particular, do not treat the documented Preset/Profile POST endpoints as validated until their live behavior has been confirmed.

## Engineering rules

- Keep all device I/O behind the shared API client.
- Serialize HTTP requests; the Tesseract API is documented as handling one request at a time.
- Treat device responses as untrusted input and validate their shape before updating state.
- A successful HTTP write is not proof that the device applied the requested setting. Confirm convergence from subsequent device state.
- Keep transport, state parsing, event processing, device lifecycle, and Unfolded Circle entities separate.
- Prefer focused modules and avoid abstractions that do not solve a demonstrated problem.
- Add regression tests with every behavior change.
- Automated tests must use a fake API client and must never issue POST requests to the live processor.
- Record simulator validation and physical-device validation as separate stages.

## Validation

```sh
pytest
ruff check .
```

Do not merge development or documentation branches, publish upstream, create a release, or deploy without explicit review and approval.
