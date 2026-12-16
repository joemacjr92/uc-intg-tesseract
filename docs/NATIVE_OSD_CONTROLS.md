# Native OSD and navigation controls

**Status:** Runtime implementation is committed to feature-validation and mirrored to tests-and-docs; GitHub Actions run #232 passed compile, all 104 unit tests, and Ruff. User-local validation completed 2026-12-16: OSD toggle works; navigation buttons work but currently control the Cube foreground UI rather than the Tesseract OSD.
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

The user has explicitly directed the implementation to treat the top-level `osd` status field as the current visibility indicator, with numeric `0` meaning the OSD is off. This is the agreed working contract for the feature; it has not been independently confirmed by new live captures in this session. Do not substitute `osd_wanted` or `GET /api/status?tv=1` for this field.

## 3. OSD toggle behavior

On each OSD Button press:

1. Fetch a fresh `GET /api/status?lite=1` response immediately before deciding.
2. Read the top-level `osd` field.
3. If `osd == 0`, call `POST /api/osd?show=1`.
4. If `osd == 1`, call `POST /api/osd?show=0`.
5. If the status request fails, the field is missing, or its value is not a supported binary value, fail safely and do not issue a show/hide request.

Do not rely on a cached/polled OSD value. Do not infer visibility from `osd_wanted`. Do not add an OSD state sensor, a background polling task, or an extra visibility entity.

The device-level toggle operation must serialize its read/decide/write sequence so concurrent presses cannot both read the same state and issue the same command. Use the existing shared `TesseractApiClient` for both requests. Validate the API response and report a failed command if the request fails or the API explicitly rejects it.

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
- Add `intg_tesseract/native_button.py` with `TesseractNativeButton` and the seven fixed definitions.
- Register the factory through `driver.py`; entity IDs are `button.<device-id>.osd` and `button.<device-id>.nav_<direction>`.
- Register the seven entities in `driver.py` using the existing entity factory pattern.
- Use stable, device-scoped entity IDs.
- Follow the existing momentary Button command handling, connection checks, availability behavior, and error reporting.
- Do not add an OSD sensor, OSD state polling, or a new background task.
- Do not change existing DTM buttons, selectors, numbers, sensors, or their behavior.

The OSD operation belongs on the device because it coordinates state observation and the explicit show/hide write. Navigation methods should also live on the device so API transport and response validation remain centralized.

## 6. Error handling

- Reject commands while the device is disconnected.
- Both write operations require a mapping response with `ok is True`; missing, false, or malformed success responses are treated as failures. HTTP/transport failures are also reported as failed commands.
- Log failures with the device name and action, without flooding logs during normal use.
- For OSD, do not send a command when visibility cannot be determined confidently.
- For navigation, report a failed command if the API request fails or explicitly rejects it.

## 7. Test and validation plan

### Unit tests

Implemented in `tests/test_native_button.py` and `tests/test_native_controls_device.py`. GitHub Actions run #232 passed: 104 unit tests, compile check, and Ruff.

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

**Not performed as a separate live simulator session.** A code-level compatibility review of `joemacjr92/uc-simulator` `feature-validation` (HEAD `36f6fa83b9754796fdee6822407e9db332dfc696`) confirms its generic `ButtonEntity` accepts `entity_type=button`, supports AVAILABLE/UNAVAILABLE states, and builds the UC `push` command. This does not prove the seven entities were displayed or pressed in a running simulator.

- All seven entities appear as Buttons.
- OSD press invokes the intended toggle path.
- Each navigation Button sends its fixed action.
- Disconnected/unavailable behavior is consistent with existing entities.

### Physical Tesseract validation

**User-local validation completed 2026-12-16.** The user reports that the OSD toggle works correctly. Navigation buttons are functional but appear to control the Cube rather than the OSD. This matches the API contract: /api/key sends Android key events to the foreground app and does not guarantee OSD-specific routing. The user considers this acceptable for now; do not block release preparation on changing navigation routing.

The osd == 0 means off assumption remains the approved integration contract. The successful local test confirms practical OSD toggle behavior in the user's setup, but does not establish a universal firmware guarantee across versions.

- Confirm repeated presses alternate correctly after automatic OSD dismissal (only if the user later wants additional edge-case testing).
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
- The user-approved `osd == 0` means off contract is sufficient to proceed with implementation; no additional live-discovery gate is required.


## 9. Local validation update (2026-12-16)

The user has tested the native controls locally:

- OSD: works correctly. The OSD Button toggles the Tesseract OSD as intended.
- Navigation: Up, Down, Left, Right, Select, and Back all send working key actions, but the observed target is the Cube/foreground Android UI rather than the Tesseract OSD.
- Disposition: this is not a blocker. The user explicitly considers the navigation limitation acceptable for now. Do not expand scope or attempt to change routing as part of release preparation.

The behavior is consistent with the API semantics: /api/key forwards Android key events to the foreground app. It is not an OSD-exclusive navigation interface. Keep the existing six fixed buttons and mappings unchanged.

This is user-reported local validation. Do not relabel it as a simulator test or claim every firmware/app state will route keys identically.
