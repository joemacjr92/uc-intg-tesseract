# Tesseract Video Processor — Unfolded Circle Integration

An integration for monitoring and controlling a Tesseract Video Processor from an Unfolded Circle Remote.

## Project status

**Implemented:** 22 read-only sensors, six tone-mapping Number entities, and an Aspect Ratio Select entity. All six Number entities have been validated in the UC simulator, including their initial values and adjustment behavior. The Load Profile selector implementation is retained in the codebase but is not registered with the Remote.

The 22 sensors cover playback state and separate input/output signal information. Playback state is polled from the incremental event endpoint every two seconds; signal information is refreshed independently every 30 seconds.

The Load Profile selector code remains available for future work, but it is intentionally not exposed as a Remote entity. Its live load command remains unresolved: an earlier live-device test returned an API-level error despite HTTP 200.

Six slider-style Number entities expose the Tesseract picture adjustments:

- Brightness (\`bright_adj\`)
- Punch (\`punch_adj\`)
- Highlights (\`hl_adj\`)
- Highlight Colour (\`colour_adj\`)
- Shadows (\`shadow_adj\`)
- Depth (\`depth_adj\`)

Their current values and API limits are read from \`GET /api/status\`. The controls refresh at a conservative 60-second interval, and increments/decrements first refresh the current value. Explicit slider or stepper commands write only the selected setting through \`POST /api/params\`; connection and state synchronization never write settings. Depth uses the API's native 0..5 range, with 2.5 as its midpoint.

The Aspect Ratio Select exposes Auto, 1.78:1, 1.85:1, 2.00:1, 2.20:1, 2.39:1, and 2.76:1. It reads the selected override from `params.aspect_force` in `/api/status` and writes only that parameter through `/api/params`. The option list is fixed for now, based on the OSD choices observed on the live device.\n\nThe six controls use the ranges observed in the live API discovery: -5..5 for the first five, and 0..5 for Depth. The first five use 1.0 increments; Depth uses 0.5 increments.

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
        number.py
        number_parser.py
        number_specs.py
        preset_parser.py
        probe.py
        selector.py
        sensor.py
        setup_flow.py
        signal_parser.py
        signal_state.py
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
