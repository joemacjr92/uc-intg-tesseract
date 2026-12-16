# Tesseract VP — Remote-oriented integration review

**Review date:** 2026-12-15  
**Repository:** [joemacjr92/uc-intg-tesseract](https://github.com/joemacjr92/uc-intg-tesseract)  
**Documentation branch:** `tests-and-docs`  
**Runtime branch reviewed:** `feature-validation`  
**Scope:** Review the documented Tesseract API and current UC integration for useful, practical Remote controls. Prefer a small set of high-value actions over exposing every available API setting.

## 1. Executive summary

The integration already exposes a substantial set of controls. The most useful next addition appears to be **DTM preset recall**, provided the three documented slot-load operations are first validated against the physical Tesseract.

Recommended direction:

- Add three momentary Remote Button entities for recalling DTM preset slots 1, 2, and 3, after live validation.
- Do not add a DTM slot Select unless the API provides a reliable active-slot value that can be synchronized back to the entity.
- Do not add more fine-grained Number entities.
- Keep the existing Aspect Ratio Select; it is already a useful Remote-oriented control and has prior physical validation.
- Defer full preset/profile administration and other advanced API surfaces.
- Consider a separate review of the existing 18 Number entities before adding further tuning controls.

No runtime changes were made as part of this review.

## 2. Current integration inventory

The pre-DTM review snapshot contained 41 entities. The current `feature-validation` runtime adds three DTM preset Buttons, bringing the inventory to 44:

| Entity type | Count | Source / purpose |
|---|---:|---|
| Playback sensors | 11 | `/api/events` |
| HDMI signal sensors | 11 | `/api/info` |
| Number entities | 18 | Tone-mapping and picture adjustments |
| Aspect Ratio Select | 1 | Forced aspect override, `params.aspect_force` |
| DTM preset Buttons | 3 | Momentary recall of slots 1–3 |
| **Total** | **44** | |

The current refresh model is:

- `/api/events`: every 2 seconds.
- `/api/info`: every 30 seconds.
- `/api/status`: every 60 seconds.

This is a sensible division of responsibilities. Keep the shared HTTP client and current polling architecture; the DTM preset feature should not require additional polling or a new sensor.

The existing 18 Number controls are:

1. Brightness
2. Punch
3. Highlights
4. Highlight Colour
5. Shadows
6. Depth
7. Scene Brightness
8. Mid-tone Scaling
9. Mid-tone Contrast
10. Highlight Brightness
11. Highlight Dimming
12. White-hot
13. Clip Guard
14. Shadow Depth
15. Shadow Detail
16. Deep Lift
17. Auto Black Floor Limit
18. Auto Black Floor Speed

The current entity count may already be more detailed than ideal for a Remote. Do not add more Number entities as part of this API review.

## 3. Recommended next feature: DTM preset recall

The updated API reference documents three distinct DTM preset slots:

- `GET /api/dtm-presets` — discover the DTM preset slots and their names.
- `GET /api/preset?dtm=1` — load DTM preset slot 1.
- `GET /api/preset?dtm=2` — load DTM preset slot 2.
- `GET /api/preset?dtm=3` — load DTM preset slot 3.

The API also documents slot save/delete operations. Those are administrative/destructive operations and are **not** recommended as Remote entities.

### Proposed Remote entities

After live validation, expose three momentary Buttons:

- Load DTM Preset 1
- Load DTM Preset 2
- Load DTM Preset 3

These are direct, understandable actions that fit naturally on a Remote or in an activity.

Do not implement these as a Select at this stage. The available status evidence exposes whether DTM is active, but does not establish a reliable active DTM slot number. A Select would imply state synchronization that the API evidence does not currently support.

If the API returns useful slot names, investigate whether the integration framework can surface them as descriptions or logs without creating a misleading stateful entity. Fixed button names are acceptable for the first implementation.

### Required physical validation — not yet complete

The documented API route is not proof that the live device accepts and applies it. Before implementing the entities, validate all three slots against the physical Tesseract.

Device used during API discovery: `Joseph's Fire TV Cube`, `10.0.0.21:8090`.

Read-only discovery request:

```http
GET http://10.0.0.21:8090/api/dtm-presets
```

Capture a baseline:

```http
GET http://10.0.0.21:8090/api/status
```

Then, with the user's approval to change the active DTM settings, test each load route individually:

```http
GET http://10.0.0.21:8090/api/preset?dtm=1
GET http://10.0.0.21:8090/api/preset?dtm=2
GET http://10.0.0.21:8090/api/preset?dtm=3
```

For each slot:

1. Record the complete HTTP response and any application-level success/error fields.
2. Compare relevant DTM parameters in `/api/status` before and after loading.
3. Confirm that the selected settings actually change to the expected slot values.
4. Confirm that the settings remain applied on a subsequent status read.
5. Record any behavior that differs between slots.

Do not call save or delete endpoints during validation. Do not treat HTTP 200 alone as success; inspect the response body and verify state convergence.

Until these checks pass, DTM preset recall remains a **candidate feature**, not an implemented or validated capability.

## 4. Existing Aspect Ratio Select

Keep the current Aspect Ratio Select as implemented.

The integration currently writes the `aspect_force` parameter through `POST /api/params` and reads `params.aspect_force` from `/api/status`. This has prior physical validation.

The API reference's newer direct aspect-ratio endpoint is not a reason by itself to replace the existing mechanism. The existing Select is a useful Remote feature and its established behavior should be preserved unless a concrete defect is found.

## 5. Existing Number controls: avoid further expansion

The integration currently has 18 Number entities. That is already a large amount of fine adjustment for a Remote.

The more immediately understandable everyday controls include:

- Brightness
- Punch
- Highlights
- Shadows
- Depth
- Scene Brightness

The following are candidates for a later usability review because they are more specialized or fine-grained:

- Highlight Colour
- Mid-tone Scaling
- Mid-tone Contrast
- Highlight Brightness
- Highlight Dimming
- White-hot
- Clip Guard
- Shadow Depth
- Shadow Detail
- Deep Lift
- Auto Black Floor Limit
- Auto Black Floor Speed

This is a review list, not a removal decision. Do not remove or rename existing controls without checking actual use and obtaining agreement. The immediate recommendation is simply to add no more Number entities.

## 6. Other documented API capabilities considered

| API capability | Recommendation | Reason |
|---|---|---|
| Full presets | Defer | The earlier query-string load attempt returned HTTP 200 but an application-level error: `{"ok":false,"error":"give the preset a name"}`. Newer documented routes still need live validation. Full presets represent broader configuration than DTM-only recall. |
| Profile mappings | Defer | More like automatic configuration/administration than a direct Remote action; write semantics and state convergence are unvalidated. |
| PJLink projector blank/unblank | Possible future investigation | Potentially useful, but may duplicate projector control already available elsewhere in the system. Confirm the actual use case first. |
| PJLink power/mute | Defer | Likely duplicates existing activities and audio/projector control. |
| Cube sleep/power | Defer | Better handled at activity or system level unless a specific Remote workflow requires it. |
| Lens memories | Exclude for current setup | The documented feature is specific to XGIMI TITAN; the theater projector is a Sony VPL-XW5000ES. |
| CEC device commands | Defer / exclude | Overlap with existing Remote buttons and activity control. |
| Scenes and app launching | Defer | Better suited to activities, Kodi, or system-level workflows than a growing set of integration entities. |
| Calibration, LUT, waveform, histogram, image-analysis controls | Exclude from Remote scope | These are specialist configuration/diagnostic features, not routine Remote actions. |

## 7. Implementation constraints for the DTM work

Once physical validation is complete and the feature is approved:

1. Re-check the current remote heads of `feature-validation` and `tests-and-docs`.
2. Read this review, `docs/DEVELOPMENT_HANDOFF.md`, `docs/ARCHITECTURE.md`, `API.md`, and the relevant API discovery notes.
3. Inspect the current runtime API client, device methods, entity registration, and tests. Do not assume the reviewed snapshot is still current.
4. Implement runtime changes on `feature-validation` only.
5. Reuse the existing serialized API client and established error handling.
6. Model each slot recall as a momentary Button, not a switch or stateful Select.
7. Add focused unit tests for request method/path/parameters, response errors, and failure handling. Mock API writes in automated tests.
8. Run compile checks, the full unit suite, Ruff, and the UC simulator validation.
9. Mirror runtime files byte-for-byte to `tests-and-docs`; keep tests and documentation there.
10. Complete physical Remote testing and live Tesseract testing separately, and record each validation level accurately.

Do not change `main`, merge branches, create tags, publish releases, or force-push without explicit approval.

## 8. Review outcome

**Next proposed task:** validate and, if successful, implement three DTM preset recall Buttons.

**Not part of that task:** adding more Number controls, pruning existing Number controls, implementing full presets or profile administration, adding a DTM active-slot sensor, or exploring unrelated API features.

**Current validation status:** DTM preset slot discovery and recall are documented in the upstream API reference but have not yet been confirmed by successful live responses and verified state convergence on the physical Tesseract.


---

## 2026-12-15 live DTM API validation update

This section supersedes the earlier statement in this review that physical DTM discovery and recall validation had not yet been attempted. The physical API acceptance checks below are now complete. The separate question of whether the loaded settings take effect in active HDR10 processing remains unverified.

**Physical Tesseract used:** `10.0.0.16:8090` (the active address for this validation; older references in this document to `10.0.0.21` are historical and should not be reused).

**PC used for the PowerShell tests:** `10.0.0.20`.

### Results

1. TCP connectivity: `Test-NetConnection 10.0.0.16 -Port 8090` returned `TcpTestSucceeded : True`.
2. `GET /api/status?lite=1`: succeeded. At the time of the check, the response reported DTM inactive and `reason=no HDR10 video yet`.
3. `GET /api/dtm-presets`: HTTP 200, response:

   ```json
   {"slots":[{"slot":1,"name":"DTM 1"},{"slot":2,"name":"DTM 2"},{"slot":3,"name":"DTM 3"}]}
   ```

4. Recall requests were issued individually while no video was playing:
   - `GET /api/preset?dtm=1` returned `ok: true`.
   - `GET /api/preset?dtm=2` returned `ok: true`.
   - `GET /api/preset?dtm=3` returned `ok: true`.

### What this proves — and what it does not

- **Confirmed:** the physical processor is reachable; slot discovery returns three named slots; each of the three direct recall requests receives an application-level success response (`ok=true`).
- **Not confirmed:** the DTM parameters changed to the expected saved values, remained converged on subsequent status reads, or altered active HDR10 image processing. No HDR10 playback was active during these checks, and no before/after parameter comparison was captured.
- No DTM save or delete operation was called. No slot was populated or modified as part of this validation.

The API acceptance checks are sufficient to proceed with the agreed integration implementation. Treat active HDR10 processing/state-convergence validation as a separate later physical test, not as evidence already obtained.

### Current implementation decision

The feature remains unimplemented in the integration. The approved scope is three momentary Remote Button entities for DTM slot recall, using the existing serialized API client:

- Load DTM Preset 1
- Load DTM Preset 2
- Load DTM Preset 3

Use `GET /api/dtm-presets` to discover and validate the three slot entries. Use `GET /api/preset?dtm=<slot>` for recall. Keep the API request method/path explicit in unit tests.

Do not add a DTM Select or DTM active-slot sensor; no authoritative active-slot state has been established. Do not add save/delete controls, full-preset/profile administration, parameter comparisons, or empty-slot population. Do not add a new polling loop or separate HTTP client.

### Implementation sequence

1. Re-fetch and inspect current remote heads and current source before coding.
2. On `feature-validation`, add focused DTM slot parsing and device methods for discovery and recall, reusing `TesseractApiClient`.
3. Add exactly three momentary Button entities and register them in the driver.
4. Add mocked unit tests for discovery parsing, exact GET route/parameters, `ok=true`, negative/malformed responses, transport failures, and disconnected behavior. Automated tests must not write to a live processor.
5. Run compile checks, the complete unit suite, Ruff, and simulator validation.
6. Mirror runtime files byte-for-byte to `tests-and-docs`; keep tests and documentation on `tests-and-docs`.
7. Test on the physical Remote. Separately, when HDR10 playback is available, compare relevant DTM settings before/after recall and assess actual processing behavior.

No runtime implementation or change to `main` was made during this validation/review session.


## 9. DTM Button implementation status (2026-12-15)

The physical API acceptance checks recorded above are complete, and the initial three-button runtime implementation was added to `feature-validation` and mirrored to `tests-and-docs`.

The initial implementation used generic labels. A subsequent user clarification established the intended behavior: **the three button display names must be the exact names returned by `GET /api/dtm-presets`**, not labels generated from the slot number.

### Current intended behavior

- Keep exactly three momentary Button entities with stable IDs:
  - `button.<device_identifier>.dtm_preset_1`
  - `button.<device_identifier>.dtm_preset_2`
  - `button.<device_identifier>.dtm_preset_3`
- Parse each slot's `slot` and `name` fields from `GET /api/dtm-presets`.
- Use the API-provided name as the displayed button name, preserving the returned text.
- Recall by numeric slot with `GET /api/preset?dtm=<slot>`; never derive the slot from the name.
- Discover names on initial connection and reconnection.
- Publish changed entity definitions through `BaseIntegrationDriver.update_entity()`, supported by the pinned `ucapi-framework==1.10.0`.
- Retain the last valid names if discovery fails temporarily.
- Do not add a DTM Select, active-slot state, save/delete operations, periodic polling, or another HTTP client.

The API reference documents the response shape with placeholder names; the exact names returned by the live processor were not preserved in the earlier discovery notes. The implementation must therefore remain fully data-driven and must not hardcode example names.

### Future synchronization

Names changed through the Tesseract UI will be picked up on the next integration connection/reconnection. Periodic rediscovery may be added later if needed. It is explicitly deferred for this implementation so that the existing conservative polling model is preserved.

### Validation status

- **Live Tesseract API:** discovery and all three recall requests were accepted. This proves API acceptance, not parameter convergence or actual HDR10 processing.
- **UC simulator:** the original three buttons were confirmed working by the user. Dynamic name refresh still requires validation after this correction.
- **Physical Unfolded Circle Remote:** dynamic name refresh has not yet been validated.
- **Unit tests / CI:** `tests-and-docs` run **198** passed: compile, all 88 unit tests, and Ruff. The corrected DTM parser, device, and button tests cover API names, stable IDs, name updates, and retention after discovery failure.

No changes have been made to `main`, and no branch promotion, merge, tag, or release has been performed.


## 10. DTM feature closure and remaining Remote opportunities (2026-12-15)

### DTM implementation accepted

The user has completed the agreed simulator/device validation:

- The three displayed button names are the exact names returned by `GET /api/dtm-presets`.
- Pressing the buttons recalls the corresponding DTM preset on the Tesseract device.
- If a preset name is changed in the Tesseract UI, the integration's entity name does not refresh immediately. It refreshes after the integration is reloaded. This behavior is explicitly accepted for now.
- No periodic name polling or additional synchronization mechanism is requested.
- Physical Unfolded Circle Remote validation is not required.
- HDR10 playback/processing validation is not required for integration acceptance. If the Tesseract accepts a recall but does not apply the expected DTM behavior during HDR10 playback, that is a Tesseract/firmware issue outside this integration's acceptance scope.

**DTM status: implementation accepted and closed.** Do not reopen validation or add synchronization work unless the user asks.

### Other API features worth considering for the Remote

The following is the existing candidate inventory, not authorization to implement any item.

| Candidate | API surface | Remote fit | Current assessment |
|---|---|---|---|
| PJLink projector picture blank/unblank | `GET/POST /api/pjlink`, `do=blank|unblank` | Potentially useful one-touch picture mute | **Best candidate to investigate next**, but first establish whether it duplicates existing Sony projector/Remote activity controls and whether the Tesseract's PJLink target is configured. |
| PJLink projector power on/off | `POST /api/pjlink`, `do=on|off` | Could be convenient as direct actions | Defer until the blank/unblank use case is assessed; likely overlaps existing projector and activity control. |
| PJLink projector mute/unmute | `POST /api/pjlink`, `do=mute|unmute` | Less clear than picture blanking | Defer; API documentation says mute affects picture and sound, so avoid confusing it with picture-only blanking. |
| Full saved presets | `GET /api/presets`, `POST /api/presets`, `/api/preset?load=...` | Could expose named picture configurations | Defer. Earlier request returned an application-level error; live write semantics and state convergence remain unverified. Keep distinct from the accepted DTM-only buttons. |
| Profile mappings | `GET/POST /api/profiles` | Automatic source-to-preset selection | Defer. Primarily configuration/automation rather than a direct button; write behavior and resulting state are unverified. |
| Scenes | `GET /api/scenes`, scene execution | Could provide one-tap multi-step actions | Defer. Existing Remote activities and system automation may already be a better home. Do not duplicate workflows without a specific use case. |
| App launching | `GET /api/scenes?apps=1` and scene `open=` steps | Could launch a source app | Defer; likely belongs in existing source/Kodi activity controls. |

| Tesseract OSD toggle and navigation | `POST /api/osd?show=1|0`; `POST /api/key?code=...` | One-touch OSD toggle plus directional/select/back controls | **Selected and implemented as seven native momentary Buttons.** See [Native OSD and navigation controls](NATIVE_OSD_CONTROLS.md). The OSD toggle uses the user's accepted `osd` 0/1 working assumption and a serialized fresh read/decide/write sequence; navigation is limited to Up, Down, Left, Right, Select, and Back. Unit/CI, simulator, and physical validation must be tracked separately. |
| Android key forwarding | `POST /api/key?code=<keycode>` | Navigation/playback keys sent to the foreground app | Defer. This is generic Fire OS/app control and likely overlaps the Fire TV Cube's existing remote integration. Only consider a small set if a concrete key/action is missing. |
| Tesseract HDMI input enable/disable | `POST /api/hdmi?on=1|0` | Selectively starts/stops the processor's HDMI input path | **Potentially useful**, especially if the HDMI input path is part of a regular activity. Confirm actual signal-chain use and avoid duplicating source/input selection already handled by activities. |
| Health/problem history | `GET /api/health` | Read-only reports for HDCP, update, rollback, crash, and panic problems | Possible diagnostic sensor or compact status surface, but low priority for normal Remote operation. More useful for troubleshooting than everyday control. |
| CEC commands | `GET/POST /api/cec` | Could expose display/AVR/source commands | Defer. Broad overlap with existing Remote buttons and activity control; no concrete gap has been established. |
| Cube sleep | `POST /api/power?do=sleep` | Could be a direct device action | Defer; prefer activity/system-level power handling unless a specific workflow requires it. |
| Lens memory recall | `GET/POST /api/lens` | Not applicable to the current projector setup | Excluded: documented lens integration is for XGIMI TITAN, while this theater uses a Sony VPL-XW5000ES. |
| IR learning/blasting and administration | `GET/POST /api/ir` | Potentially broad control of other devices | Not a focused Tesseract Remote feature; avoid turning this integration into a general-purpose IR manager. |
| Calibration/LUT/pattern generation and image analysis | `/api/calib`, `/api/lut`, histogram/curve data | Specialist setup/diagnostics | Exclude from routine Remote entities. |

### Suggested next investigation

Start with the PJLink picture blank/unblank capability only. It has the clearest potential single-action Remote use, but no implementation decision should be made until the user confirms a real workflow gap. Do not add power, mute, or status entities as a bundle.

Before any implementation, verify the live PJLink configuration/status and identify whether the Remote already has an equivalent control for the Sony projector. API documentation alone is not evidence that PJLink is configured or that the commands work on this device.


## 11. Native OSD/navigation local validation update (2026-12-16)

The seven native Button entities have now been tested locally by the user.

- The OSD toggle works correctly.
- All six navigation buttons are functional, but the observed effect is on the Fire TV Cube/foreground Android UI rather than within the Tesseract OSD.
- The user considers this acceptable for now. It is not a release blocker and does not authorize additional navigation-routing work.

This matches the API contract documented in Section 10: /api/key forwards Android key events to the foreground app. The endpoint does not promise OSD-exclusive navigation. Keep the current fixed key mappings and entity set; do not add arbitrary Android keys or expand the scope.

The OSD implementation still uses the user's approved top-level osd 0/1 working assumption and a fresh serialized read/decide/write operation. The successful local test confirms behavior in the user's setup; it is not a claim that field semantics are guaranteed across all firmware versions.

**Current disposition:** DTM feature closed and accepted; native OSD toggle locally validated; navigation behavior accepted with the foreground-app limitation. No new Remote feature is authorized by this update.
