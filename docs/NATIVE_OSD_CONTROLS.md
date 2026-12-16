# Native OSD and navigation controls

**Status:** Design approved; API state semantics still require live verification.  
**Target runtime branch:** `feature-validation`  
**Authoritative documentation branch:** `tests-and-docs`  
**Scope:** Tesseract VP native Remote Button entities only.

## 1. User-facing design

Add seven momentary Button entities to the Tesseract VP integration:

| Remote name | Entity ID suffix | Action |
|---|---|---|
| OSD | `osd` | Toggle the Tesseract on-screen display |
| Up | `nav_up` | Android key code 19 |
| Down | `nav_down` | Android key code 20 |
| Left | `nav_left` | Android key code 21 |
| Right | `nav_right` | Android key code 22 |
| Select | `nav_select` | Android key code 23 |
| Back | `nav_back` | Android key code 4 |

All seven controls are momentary Button entities. OSD is not a Switch and there are no separate Show and Hide buttons. Navigation controls are not a general-purpose Android key-code interface.

No OSD visibility sensor or other OSD state entity is requested.

## 2. Documented API

The repository's canonical `API.md` documents:

- `POST /api/osd?show=1` to show the OSD.
- `POST /api/osd?show=0` to hide the OSD.
- `POST /api/key?code=<keycode>` to send an Android key code to the foreground app.
- `GET /api/status` includes top-level `osd` and `osd_wanted` fields.
- `GET /api/status?tv=1` is described as marking the OSD as showing.

The API reference does **not** currently define the exact semantics, types, freshness, or relationship of `osd` and `osd_wanted`. It also does not establish whether `?tv=1` is a read-only observation, a query mode with side effects, or simply a special status representation.

Therefore, the documented API is sufficient to send explicit show/hide and navigation commands, but is not yet sufficient to implement a dependable toggle.

## 3. OSD toggle behavior and unresolved prerequisite

A button press must determine the current OSD visibility and then request the opposite explicit state:

1. Read a reliable current visibility value.
2. If currently visible, call `POST /api/osd?show=0`.
3. If currently hidden, call `POST /api/osd?show=1`.
4. Treat missing, malformed, stale, or contradictory state as an unsuccessful operation; do not guess and do not blindly invert a cached value.

Before implementation, perform live API discovery on the target Tesseract:

1. Capture `GET /api/status?lite=1` with the OSD visibly hidden.
2. Capture `GET /api/status?lite=1` with the OSD visibly open.
3. Compare the exact values and JSON types of `osd` and `osd_wanted`.
4. Repeat after closing the OSD and after any automatic OSD timeout, if applicable.
5. Separately compare `GET /api/status?tv=1` with the OSD hidden and visible. Confirm whether this request is safe to poll and whether its response reliably distinguishes the two states.
6. Verify the response from explicit show and hide commands and determine whether the status fields converge immediately or asynchronously.

Record raw response excerpts (with unrelated data removed) and conclusions in [API discovery](API_DISCOVERY.md) before implementing the toggle.

**Implementation gate:** Only use a field or query mode as the toggle source if the live test demonstrates that it reliably represents actual current visibility, including transitions and automatic dismissal. Prefer actual visibility over an intent/requested-state field. If no reliable observation exists, stop and bring the limitation back for a design decision rather than shipping a misleading toggle.

Rapid repeated presses are another consideration. The eventual device-level toggle operation should serialize its read/decide/write sequence so two concurrent presses cannot both read the same state and issue the same command. It should use the existing shared API client and should not add a polling loop or state sensor.

## 4. Navigation behavior

Each navigation Button sends one documented Android key code through `POST /api/key?code=<keycode>`:

| Button | Android key code |
|---|---:|
| Up | 19 |
| Down | 20 |
| Left | 21 |
| Right | 22 |
| Select / Center | 23 |
| Back | 4 |

The integration should expose only these six fixed actions. Do not expose arbitrary key codes, Enter, Menu, media transport, or other Android keys as part of this feature.

The key endpoint targets the app in the foreground. This means the same button may be interpreted by the Tesseract OSD, Tesseract control UI, or another foreground application depending on what is active. This is expected API behavior, not a guarantee that every key press will navigate the OSD.

## 5. Runtime architecture

Follow the existing integration structure and Button implementation pattern:

- Add device-level methods in `TesseractDevice`; entities must not make their own HTTP requests.
- Use the existing shared `TesseractApiClient` for every request.
- Add a focused button module (or equivalent small module) for OSD and navigation actions.
- Register the seven entities in `driver.py` using the existing entity factory pattern.
- Use stable, device-scoped entity IDs.
- Follow the existing momentary Button command handling, connection checks, availability behavior, and error reporting.
- Do not add an OSD sensor, OSD state polling, or a new background task.
- Do not change existing DTM buttons, selectors, numbers, sensors, or their behavior.

The OSD operation belongs on the device because it coordinates state observation and the explicit show/hide write. Navigation methods should also live on the device so API transport and response validation remain centralized.

## 6. Error handling

- Reject commands while the device is disconnected.
- Validate response shape and any documented success indicator; do not treat an arbitrary HTTP response as proof of success.
- Log failures with the device name and action, without flooding logs during normal use.
- For OSD, do not send a command when visibility cannot be determined confidently.
- For navigation, report a failed command if the API request fails or explicitly rejects it.

## 7. Test and validation plan

### Unit tests

- Entity factory creates exactly seven expected Button entities with stable IDs and names.
- Each navigation Button maps to the correct fixed key code.
- Each entity accepts the supported momentary press command and rejects unsupported commands consistently with existing buttons.
- Disconnected devices reject commands without making HTTP requests.
- API request failures and explicit API rejection are handled consistently.
- OSD hidden -> press -> show request.
- OSD visible -> press -> hide request.
- Unknown, malformed, or contradictory visibility -> no show/hide write.
- Concurrent OSD presses cannot race through the read/decide/write sequence.

### Simulator validation

- All seven entities appear as Buttons.
- OSD press invokes the intended toggle path.
- Each navigation Button sends its fixed action.
- Disconnected/unavailable behavior is consistent with existing entities.

### Physical Tesseract validation

- Confirm OSD hidden -> button press -> visible.
- Confirm OSD visible -> button press -> hidden.
- Confirm repeated presses alternate correctly.
- Confirm behavior after automatic OSD dismissal.
- Confirm Up, Down, Left, Right, Select, and Back work in the intended Tesseract OSD context.
- Confirm commands fail safely when the API is unavailable.

Keep validation claims separate: unit/CI, simulator, and physical Tesseract results are distinct. Do not claim physical validation based solely on a simulator test.

## 8. Branch and change-control policy

- Runtime implementation and runtime tests that ship with the integration are developed on `feature-validation`.
- Authoritative tests, CI, and development documentation live on `tests-and-docs`.
- Any runtime files mirrored between these branches must remain byte-identical.
- Do not modify `main`, create a release, tag, merge, or force-push as part of this work without explicit user approval.
- Do not begin runtime implementation until the OSD visibility discovery prerequisite in Section 3 has been completed and recorded.
