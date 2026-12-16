# Integration architecture

This document describes the current implementation on the `main`-based validation line. The API reference and live-discovery notes are supporting evidence; runtime behavior and tests in this branch are authoritative for the integration itself.

## Component boundaries

```text
Unfolded Circle runtime
         |
    driver / setup
         |
   TesseractDevice
         |
   +-----+------------------------------+
   |                 |                  |
API client       state parsers      control state
(serialized)     events / info      /api/status
   |                 |                  |
   +-----------------+------------------+
                     |
                 UC entities
            sensors / select / numbers / buttons
```

## API client

- Owns the HTTP session lifecycle.
- Builds requests against the Tesseract API base path.
- Serializes requests because the processor handles one request at a time.
- Converts transport and HTTP failures into integration exceptions.
- Does not interpret Tesseract response fields.

## Device coordinator

- Owns the API client and device lifecycle.
- Coordinates initial state acquisition, event polling, signal refresh, control-state refresh, and state publication.
- Keeps playback, signal, and control state distinct.
- Does not issue setting writes during connection, polling, or entity synchronization.

## State and parser

- Parsers validate and normalize actual API response structures.
- Playback state is sourced from `/api/events`.
- Input/output signal state is sourced from `/api/info`.
- Number-control values and API limits, together with the selected aspect-ratio override, are sourced from `/api/status`.
- DTM preset slot numbers are discovered once during connection setup from `/api/dtm-presets`; they are not polled.
- Current values, historical diagnostics, defaults, and limits remain separate concepts.
- Invalid, incomplete, non-finite, or otherwise unsupported status data must not be treated as a valid numeric value.

## Events and snapshots

- Event cursor and event payload handling follow the observed `/api/events` response and retention behavior.
- Event polling runs every two seconds.
- Signal snapshots refresh every 30 seconds.
- Number-control values, limits, and aspect-ratio override refresh every 60 seconds; a failed refresh retains the last valid values.
- The shared HTTP client serializes all requests.

## Entities

- Playback and input/output signal information is exposed through read-only sensors.
- Aspect Ratio is a Select populated from the fixed OSD choices. Its current override is read from `params.aspect_force` in `/api/status`; explicit selections write only `aspect_force` through `/api/params`. Unknown device values are not mapped to a guessed option.
- The Load Profile selector implementation is retained but is not registered with the Remote; its live write behavior remains unresolved.
- Eighteen Number entities expose the supported picture controls. Their names, API keys, ranges, steps, scaling, and adjustment behavior are defined by the current runtime configuration and tests. Do not substitute the older six-control scope documented in the historical bootstrap branch.
- Three momentary Buttons recall DTM preset slots 1, 2, and 3. Their stable entity IDs are slot-based, while their displayed names come directly from each API slot's `name`. Names are discovered on initial connection and reconnection; changed definitions are published with the framework's `update_entity()` support. A temporary discovery failure retains the last valid names. Slot availability follows the latest successful discovery and device connection state. Pressing a button issues `GET /api/preset?dtm=<slot>` through the shared serialized client. The API response must contain `ok: true` for the command to succeed. No active-slot state is represented.
- Number commands validate the requested value against the current entity specification and device state before writing. Increment/decrement behavior respects each control's adjustment direction and step semantics.
- Only an explicit entity command sends a setting write, and the request contains only the selected parameter.

## Validation and safety constraints

- Keep one shared HTTP client and serialized API access.
- Use conservative request frequency.
- Do not assume optional fields or undocumented enum values.
- Preserve unknown and invalid values rather than guessing.
- Verify writes against subsequent device state during user-controlled hardware validation.
- Never send live-device POST writes as part of automated implementation or tests.
- Simulator, CI, and physical-device validation are distinct evidence levels; document exactly which level has passed.
