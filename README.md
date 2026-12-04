# Tesseract Video Processor — Unfolded Circle Integration

An integration for monitoring and controlling a Tesseract Video Processor from an Unfolded Circle Remote.

## Project status

**Runtime foundation — not yet a feature-complete integration.**

The repository now includes the Unfolded Circle driver entry point, setup flow, device connection shell, shared HTTP client, and CI. Device state interpretation, event handling, entities, and controls are pending validation against real Tesseract API responses.

## Technical source of truth

- [API.md](API.md): supplied Tesseract HTTP API reference. Documented behavior must be checked against real device responses before it defines state or controls.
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
