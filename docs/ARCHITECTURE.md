# Integration architecture

This document records the current component boundaries for the Tesseract Video Processor Unfolded Circle integration. It describes the integration implementation, not the complete capabilities of the Tesseract API.

## Component overview

```text
Unfolded Circle runtime
        |
   driver / setup
        |
  TesseractDevice
        |
  +-----+------------------------------+
  |             |            |         |
API client   playback     signal    number-control
(serialized) events/state snapshots   state
  |             |            |         |
  +-------------+------------+---------+
                         |
                    UC entities
                 sensors / numbers
```

## Module responsibilities

- `api_client.py`: owns the asynchronous HTTP session and serializes requests. It handles transport/HTTP behavior but does not interpret endpoint-specific response schemas.
- `device.py`: coordinates the API client, connection lifecycle, event cursor, polling, signal snapshots, saved-profile read support, and Number entity state.
- `events.py`: validates event batches, event IDs, cursor progression, and gaps.
- `state.py` / `state_parser.py`: typed playback state and response validation.
- `signal_state.py` / `signal_parser.py`: typed input/output signal state and response validation.
- `number_specs.py` / `number_parser.py`: Number entity definitions, API parameter mapping, and parsing/validation of live values and limits.
- `number.py`: Unfolded Circle Number entities and explicit command validation.
- `sensor.py`: read-only playback and input/output signal sensor entities.
- `preset_parser.py` / `selector.py`: saved Preset/Profile response parsing and retained selector implementation. The selector is deliberately not registered with the Remote while the live selection command remains unresolved.
- `probe.py` / `setup_flow.py`: setup-time connectivity check and configuration.
- `driver.py`: driver lifecycle and Remote-facing entity registration.

## State ownership and refresh

| Data | Source | Refresh behavior |
|---|---|---|
| Playback state | `GET /api/events?since=N` | Initial snapshot, then incremental polling every 2 seconds |
| Input/output signal state | `GET /api/info` | Initial snapshot and independent refresh every 30 seconds |
| Number values and limits | `GET /api/status` | Initial read and independent refresh every 60 seconds |
| Saved Preset/Profile information | `GET /api/presets` and related read endpoint | Read-only support; no Remote selection control is registered |

The Tesseract handles one request at a time. All calls share the serialized HTTP client; do not add concurrent requests or aggressive polling. A failure in signal or Number refresh must not invalidate unrelated playback state. Preserve last-known signal/Number state according to the implemented coordinator behavior.

## Remote-facing entities

- **22 read-only sensors:** 11 playback sensors and 11 input/output signal sensors.
- **18 Number entities:** supported live picture/tone-mapping controls. Current values are populated from the device rather than guessed defaults.
- **No Preset/Profile selector:** the selector implementation remains internal and is not registered with the Remote until the live API selection contract is verified.

Number entity writes occur only after an explicit Remote command. Slider/set-value commands write the selected setting; increment/decrement commands refresh the latest device value before calculating the next value. Requested values are validated before sending. Local state is updated only after a successful application-level API response.

## Safety and design constraints

- Keep transport, parsing, coordinator state, and Remote entities separate.
- Treat device responses as untrusted input; validate shapes and values before publishing state.
- Keep current values, historical diagnostics, defaults, and limits distinct.
- Do not infer enum labels from numeric ranges.
- Do not write settings during connection, polling, entity creation, or state synchronization.
- Automated tests must use a fake API client and must never POST to the physical processor.
- A successful HTTP status alone is not proof that a setting was applied; confirm convergence from subsequent device state during user-controlled hardware validation.
- Never enable Preset/Profile selection based only on the documented endpoint names. Validate request encoding, response, and resulting device state first.
