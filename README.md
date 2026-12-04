# Monoprice Tesseract Video Processor — Unfolded Circle Integration

An integration for controlling and monitoring a Monoprice Tesseract Video Processor from an Unfolded Circle Remote.

## Project status

**Framework bootstrap — not yet a functional device integration.**

The repository contains the Python project foundation and a small, testable HTTP transport layer. Device state interpretation, event handling, entities, and controls are pending validation against real Tesseract API responses.

## Technical source of truth

- API.md: supplied Tesseract HTTP API reference. Documented behavior must be checked against real device responses before it defines state or controls.
- HTP-1 integration: https://github.com/joemacjr92/uc-intg-monoprice-htp1
- Fire TV integration: https://github.com/mase1981/uc-intg-firetv
- UC simulator: https://github.com/joemacjr92/uc-simulator

Only Unfolded Circle integration projects are relevant to this repository.

## Development setup

Requires Python 3.11 or newer.

    python -m venv .venv
    source .venv/bin/activate
    python -m pip install --upgrade pip
    python -m pip install -e ".[dev]"
    pytest
    ruff check .

On Windows PowerShell, activate the environment with .venv\Scripts\Activate.ps1.

## Current structure

    intg_monoprice_tesseract/
        __init__.py
        api_client.py
        config.py
        device.py
        exceptions.py
        events.py
        state.py
        state_parser.py
    tests/
        test_api_client.py
        test_config.py
        test_state_parser.py
    docs/
        ARCHITECTURE.md
        DEVELOPMENT.md

## Branch policy

- main: project baseline and reviewed integration releases.
- dev/*: active development.
- No upstream publication, merge, or release without explicit review and approval.
