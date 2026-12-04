# Initial architecture

This document describes the proposed boundaries for the integration framework. Device-specific state and command contracts remain provisional until real API responses have been inspected.

## Component boundaries

    Unfolded Circle runtime
             |
        driver / setup
             |
       TesseractDevice
             |
       +-----+----------------+
       |                      |
    API client          state coordinator
    (serialized HTTP)    /       |       \
                      events   parser   snapshot
                                  |
                             UC entities

### API client

- Owns the HTTP session lifecycle.
- Builds requests against the documented Tesseract API base path.
- Serializes requests through one lock.
- Converts transport and HTTP failures into integration exceptions.
- Does not interpret Tesseract response fields.

### Device coordinator

- Owns the API client and device lifecycle.
- Will coordinate initial state acquisition, event polling, recovery, and state publication.
- Must not duplicate HTTP request/session ownership.

### State and parser

- The parser will validate and normalize actual API response structures.
- The state model will contain only fields confirmed by the API reference and device captures.
- Invalid or incomplete state must not silently overwrite a previously valid snapshot.

### Events

- Event cursor and event payload handling will be implemented only after the real /api/events response and rollover behavior are verified.
- Event polling is the preferred initial update mechanism described by the API reference.
- Full-state refresh will be used for initialization and recovery where confirmed by testing.

### Entities

Entity types, names, IDs, options, and numeric limits are not fixed in this bootstrap. They will be agreed after inspecting the actual status payload and supported controls.

## Initial constraints

- One shared HTTP client.
- Serialized API requests.
- Conservative request frequency.
- No webhook dependency in the initial framework.
- No assumptions about optional fields or undocumented enum values.
- Verify writes against subsequent device state.
