# Initial architecture

This document describes the component boundaries used by the integration. Device-specific state and command contracts are based on the API reference and recorded live responses.

## Component boundaries

    Unfolded Circle runtime
             |
        driver / setup
             |
       TesseractDevice
             |
       +-----+-----------------------+
       |             |               |
    API client   state parsers   control state
    (serialized) events/info     /api/status
       |             |               |
       +-------------+---------------+
                     |
                 UC entities
             sensors / select / numbers

### API client

- Owns the HTTP session lifecycle.
- Builds requests against the documented Tesseract API base path.
- Serializes requests through one lock.
- Converts transport and HTTP failures into integration exceptions.
- Does not interpret Tesseract response fields.

### Device coordinator

- Owns the API client and device lifecycle.
- Coordinates initial state acquisition, event polling, signal refresh, tone-control refresh, and state publication.
- Keeps independent playback, signal, profile, and number-control state.
- Does not issue setting writes during connection, polling, or entity synchronization.

### State and parser

- Parsers validate and normalize actual API response structures.
- Playback state comes from /api/events.
- Input/output signal state comes from /api/info.
- Tone-mapping number values and API limits come from /api/status.
- Current values, historical diagnostics, defaults, and limits remain separate concepts.
- Invalid or incomplete status data must not be interpreted as a valid numeric value.

### Events and snapshots

- Event cursor and event payload handling use the observed /api/events response and rollover contract.
- Event polling runs every two seconds.
- Signal snapshots refresh every 30 seconds.
- Tone-mapping control values and limits refresh every 60 seconds; a failed refresh retains the last valid values.
- The shared HTTP client serializes all requests because the processor handles one request at a time.

### Entities

- Playback and input/output signals are read-only sensor entities.
- Load Profile is a select populated from saved profile names. Its live write behavior is still under investigation.
- Six Number entities expose Brightness, Punch, Highlights, Highlight Colour, Shadows, and Depth.
- Number entity bounds and step are static constructor options in the UC framework. They reflect the ranges recorded in live discovery; current values and live API bounds are parsed from /api/status and used to validate commands.
- Depth is presented as a signed adjustment. The API value is translated by an offset of 2.5 so the neutral API value 2.5 appears as zero.
- Only an explicit Number entity command sends POST /api/params, and it includes only the selected setting.

## Initial constraints

- One shared HTTP client.
- Serialized API requests.
- Conservative request frequency.
- No webhook dependency in the initial framework.
- No assumptions about optional fields or undocumented enum values.
- Verify writes against subsequent device state during user-controlled hardware validation.
- Never send live-device POST writes as part of automated assistant-side implementation or tests.
