# Tesseract Video Processor — Unfolded Circle Integration

An integration for monitoring and controlling a Tesseract Video Processor from an Unfolded Circle Remote.

## Project status

**Initial read-only playback monitoring implemented.**

The integration now connects to the processor, loads the consolidated playback state, and polls the incremental event endpoint. Eleven read-only sensors expose source, playback, HDR format, output mode, aspect ratio, source resolution, frame rate, dynamic tone mapping, ALLM, paused, and watching state.

Event polling uses a two-second interval and the API cursor. If retained event history has a gap, the integration applies the complete current-state snapshot returned by the same endpoint. A failed poll clears the cached snapshot so sensors do not continue presenting stale values.

Detailed input/output signal sensors from /api/info and tone-mapping diagnostics from /api/status remain later phases. No Tesseract settings controls or write operations are implemented.

## Technical source of truth

- [API.md](API.md): supplied Tesseract HTTP API reference. Documented behavior must be checked against real device responses before it defines state or controls.
- [Project handoff](docs/PROJECT_HANDOFF.md): current implementation status, decisions, guardrails, and next steps.
- [Live API discovery](docs/API_DISCOVERY.md): recorded observations from the first read-only session against a real Tesseract device, including signal/status data, events, configuration metadata, and deferred CEC findings.
- [HTP-1 integration](https://github.com/joemacjr92/uc-intg-monoprice-htp1): primary reference for UC driver structure, state ownership, entity boundaries, and tests.
- [Fire TV integration](https://github.com/mase1981/uc-intg-firetv): reference for HTTP client and connection lifecycle patterns.
- [UC simulator](https://github.com/joemacjr92/uc-simulator): reference for testing Unfolded Circle entity behavior.

Only Unfolded Circle integration projects are relevant to this repository.

## Development setup

Requires Python 3.11 or newer.

For runtime dependencies only:

    python -m pip install -r requirements.txt

For development and testing:

    python -m venv .venv
    source .venv/bin/activate
    python -m pip install --upgrade pip
    python -m pip install -e ".[dev]"
    pytest
    ruff check .

On Windows PowerShell, activate the environment with .venv\Scripts\Activate.ps1.

## Current structure

    intg_tesseract/
        __init__.py
        __main__.py
        api_client.py
        config.py
        device.py
        driver.py
        events.py
        exceptions.py
        probe.py
        sensor.py
        setup_flow.py
        state.py
        state_parser.py
    driver.json
    Dockerfile
    tests/
    docs/

## Branch policy

- main: project baseline and reviewed integration releases.
- dev/*: active development.
- No upstream publication, merge, or release without explicit review and approval.
