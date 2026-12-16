# Tesseract Video Processor Integration for Unfolded Circle Remote 2/3

[![GitHub Release](https://img.shields.io/github/v/release/joemacjr92/uc-intg-tesseract?style=flat-square)](https://github.com/joemacjr92/uc-intg-tesseract/releases)
[![GitHub Issues](https://img.shields.io/github/issues/joemacjr92/uc-intg-tesseract?style=flat-square)](https://github.com/joemacjr92/uc-intg-tesseract/issues)

Monitor and control your Tesseract Video Processor directly from an Unfolded Circle Remote 2 or Remote 3. The integration exposes playback and HDMI signal information, eighteen live Number controls for picture settings, an Aspect Ratio Select, three DTM preset recall buttons, and native OSD/navigation buttons.

The integration reads current settings from the processor, keeps supported Remote entities synchronized, and sends commands or adjustments back to the Tesseract when you operate the controls. DTM preset buttons recall the processor's three discovered DTM slots; native buttons toggle the OSD or send navigation commands.

## Features

### Tone-mapping controls

Adjust the Tesseract's picture-processing settings directly from the Remote using eighteen Number entities:

| Control | Range | Step |
|---|---:|---:|
| Brightness | -5 to +5 | 1 |
| Punch | -5 to +5 | 1 |
| Highlights | -5 to +5 | 1 |
| Highlight Colour | -5 to +5 | 1 |
| Shadows | -5 to +5 | 1 |
| Depth | 0 to 5 | 0.5 |
| Scene Brightness | -1 to +1 | 0.05 |
| Mid-tone Scaling | 1 to 5 (API scale: 0 to 1) | 1 |
| Mid-tone Contrast | -30 to +30 | 2 |
| Highlight Brightness | 0 to 40% | 1% |
| Highlight Dimming | 0 to 100% | 1% |
| White-hot | 0 to 100% | 5 |
| Clip Guard | 0 to 200% | 1% |
| Shadow Depth | 0 to 50% | 1% |
| Shadow Detail | 0 to 50 nits | 0.1 |
| Deep Lift | -1 to +1.4 stops | 0.05 |
| Auto Black Floor Limit | 0.02 to 0.30 nits | 0.01 |
| Auto Black Floor Speed | 0.25 to 8 seconds | 0.25 |

Mid-tone Scaling is presented on the Remote as 1..5 in increments of 1 and converted to/from the Tesseract API's 0..1 scale. No stops conversion is applied. Knee is not included yet because the captured API parameters do not establish which curve parameter corresponds to that UI control. Auto Black Floor on/off is a Boolean setting and is not part of the Number entities.

The controls are read/write:

- **Current values** are read from the Tesseract rather than assumed from integration defaults.
- **Adjustments** are sent to the processor and reflected in the Remote.
- **Slider controls** set a requested value.
- **Increment and decrement** commands adjust the current device value by the supported step.
- The integration uses the limits reported by the Tesseract when available and validates requested values before sending changes.

These controls adjust the active tone-mapping settings on the processor. They do not load or save picture profiles.

### Aspect ratio selection

Choose the Tesseract's aspect-ratio override from a Select entity on the Remote:

- Auto
- 1.78
- 1.85
- 2.00
- 2.20
- 2.39
- 2.76

The selected option is read from `params.aspect_force` in `GET /api/status`. Selecting an option writes only `aspect_force` through `POST /api/params`. The option list is fixed to the choices observed on the processor; an unrecognized device value is shown as unknown rather than mapped to a guessed option. This setting is the forced aspect-ratio override, not the runtime aspect-ratio sensor or `aspect_mode`.

### DTM preset recall buttons

Three momentary Button entities are created for DTM preset slots 1, 2, and 3. Their displayed names are taken from the names reported by the Tesseract API when available. Pressing a button recalls that DTM preset; these buttons do not load the processor's general saved profiles.

The buttons are available when the corresponding preset slot has been discovered and the processor is connected.

### Native OSD and navigation buttons

Seven momentary Button entities provide direct access to native Tesseract actions:

| Button | Action |
|---|---|
| OSD | Toggles the Tesseract on-screen display using its current visibility state |
| Up | Sends the Up navigation key |
| Down | Sends the Down navigation key |
| Left | Sends the Left navigation key |
| Right | Sends the Right navigation key |
| Select | Sends the Select/Enter navigation key |
| Back | Sends the Back navigation key |

The six navigation buttons send key commands to the foreground device interface. Depending on the active application, they may control the Android/foreground interface rather than move through the Tesseract OSD specifically. All seven buttons are momentary actions and are available while the processor is connected.

### Playback sensors

The integration exposes playback and processing information reported by the Tesseract:

| Sensor | Description |
|---|---|
| Source | Current playback source |
| Playing | Playback state |
| HDR Format | HDR format reported for the playback |
| Output Mode | Current output mode |
| Aspect Ratio | Current aspect ratio |
| Source Resolution | Playback resolution |
| Frame Rate | Playback frame rate |
| Dynamic Tone Mapping | Dynamic tone-mapping state |
| ALLM | Auto Low Latency Mode state |
| Paused | Pause state |
| Watching | Watching state |

Playback state is updated from the Tesseract event interface. The integration follows the device's event updates so changes are reflected without requiring you to reconfigure the integration.

### Input and HDMI output sensors

Input and output signal details are exposed separately from playback state. This is useful when checking what the Tesseract is receiving and what it is sending to the display.

| Sensor | Description |
|---|---|
| Input Resolution | Incoming video resolution |
| Input Frame Rate | Incoming frame rate |
| Input Codec | Incoming video codec |
| Input HDR Format | Incoming HDR format |
| Input Colour | Incoming colour information |
| Input Gamut | Incoming colour gamut |
| HDMI Output Mode | Current HDMI output mode |
| Output Format | HDMI output format |
| Output Signal | HDMI output signal information |
| Output Colour | HDMI output colour information |
| Output Gamut | HDMI output colour gamut |

Signal information is refreshed independently of playback events. This keeps HDMI input/output reporting separate from the playback status stream.

## Requirements and network access

- An Unfolded Circle Remote 2 or Remote 3 running Core API **0.22.0 or newer**.
- A Tesseract Video Processor with its network API enabled.
- The integration host or Remote must be able to reach the Tesseract over the network.
- The Tesseract IP address or hostname.
- The Tesseract HTTP API port (default **8090**).

The integration communicates with the Tesseract using its HTTP API. The Remote and Tesseract do not need to share the same subnet if your network routes traffic between them and the required firewall rules allow the connection.

A DHCP reservation or static address for the Tesseract is recommended so its address does not change.

When running the integration in Docker, the Docker host must be able to reach both the Unfolded Circle Remote and the Tesseract. Host networking is used in the example below so the integration can advertise and accept the Remote connection using the host's network interfaces.

## Installation

### Option 1: Install on the Remote

1. Open the [Tesseract VP Releases page](https://github.com/joemacjr92/uc-intg-tesseract/releases).
2. Download the ARM64 package for the version you want to install. For version 0.3.0, the expected archive naming pattern is `uc-intg-tesseract_vp-0.3.0-aarch64.tar.gz`.
3. Open the Remote's web interface at `http://<remote-ip>`.
4. Navigate to **Settings → Integrations → Add Integration**.
5. Upload the downloaded `.tar.gz` package.
6. After installation, add and configure the **Tesseract VP** integration.

### Option 2: Run with Docker

Docker is an alternative for users who prefer to run integrations on a separate host. The release workflow publishes a multi-platform image for **linux/amd64** and **linux/arm64** to GitHub Container Registry.

Image:

```text
ghcr.io/joemacjr92/uc-intg-tesseract:latest
```

You can use the version-specific tag (for example, `v0.3.0`) to pin the container to a release, once that image has been published.

**Docker Compose**

```yaml
services:
  uc-intg-tesseract:
    image: ghcr.io/joemacjr92/uc-intg-tesseract:latest
    container_name: uc-intg-tesseract
    network_mode: host
    volumes:
      - ./tesseract-config:/config
    environment:
      - UC_CONFIG_HOME=/config
      - UC_INTEGRATION_INTERFACE=0.0.0.0
      - UC_INTEGRATION_HTTP_PORT=9090
      - PYTHONPATH=/app
    restart: unless-stopped
```

Start the container:

```sh
docker compose up -d
```

**Docker Run**

```sh
docker run -d \
  --name uc-intg-tesseract \
  --restart unless-stopped \
  --network host \
  -v tesseract-config:/config \
  -e UC_CONFIG_HOME=/config \
  -e UC_INTEGRATION_INTERFACE=0.0.0.0 \
  -e UC_INTEGRATION_HTTP_PORT=9090 \
  -e PYTHONPATH=/app \
  ghcr.io/joemacjr92/uc-intg-tesseract:latest
```

The `/config` volume stores the integration configuration. Keep it persistent when updating or recreating the container.

## Configuration

### Step 1: Prepare the Tesseract

1. Make sure the Tesseract is powered on and connected to your network.
2. Identify its IP address or hostname.
3. Confirm the HTTP API port. The integration defaults to **8090**.
4. Ensure the integration host or Remote can reach that address and port.

A stable IP address or DHCP reservation is recommended.

### Step 2: Add the integration

1. Install and start the integration using one of the methods above.
2. Open the Remote web configurator and navigate to **Settings → Integrations**.
3. Find **Tesseract VP** and choose **Configure** or **Add**.
4. Enter the device details:
   - **Device Name** — a friendly name used for the integration's entities.
   - **IP Address or Hostname** — the network address of the Tesseract.
   - **HTTP Port** — the Tesseract API port; defaults to **8090**.
5. Complete setup.

The integration tests the connection using the supplied address and port before saving the configuration. If the connection test fails, check the address, port, network routing, and firewall rules, then try again.

After setup, the integration creates the playback sensors, input/output signal sensors, eighteen picture Number entities, the Aspect Ratio Select entity, three DTM preset recall buttons, and seven native OSD/navigation buttons.

## Using the integration

### Monitoring playback and signal information

Use the playback sensors to see the current source and playback status. The input and HDMI output sensors provide the signal details needed to confirm the format being received by the Tesseract and the format being sent to the display.

The two groups update independently. A temporary problem retrieving signal details does not require removing or setting up the integration again; the integration retains the last valid signal snapshot and retries the refresh.

### Adjusting tone mapping

Open the Tesseract Number entities on the Remote to adjust the eighteen supported picture controls.

- Move the slider to set a value directly.
- Use the increment/decrement controls for step-by-step adjustments.
- The integration reads the current value from the processor and sends the requested change to the Tesseract.
- Changes made outside the Remote are picked up during the integration's status refresh.

The supported range and step are shown with each Number entity. Values outside the valid range or step are rejected rather than sent to the processor.

### Aspect ratio selection

Use the Aspect Ratio Select entity to choose Auto or one of the supported fixed aspect-ratio overrides. The integration reads the current `aspect_force` setting during its normal status refresh and sends only the selected `aspect_force` value when you change the option.

### DTM preset recall

Press one of the three DTM preset buttons to recall the corresponding DTM preset slot reported by the processor. The button names follow the names supplied by the Tesseract API.

### OSD and navigation

Press **OSD** to toggle the Tesseract on-screen display. Use **Up**, **Down**, **Left**, **Right**, **Select**, and **Back** to send navigation keys to the foreground device interface. These keys are not guaranteed to navigate the Tesseract OSD itself; behavior depends on the active application.

### Profile selection

The integration contains internal support for reading saved profile information, but profile selection is **not exposed as an entity on the Remote** in this release. The Remote therefore cannot load a saved Tesseract profile through this integration.

## Troubleshooting

### The integration cannot connect during setup

- Confirm the Tesseract is powered on.
- Check that the IP address or hostname is correct.
- Confirm the HTTP port (default **8090**) matches the Tesseract configuration.
- Check that the Remote or Docker host can reach the Tesseract across your network.
- Check firewall rules between the integration and the processor.

### Sensors show unknown or unavailable

- **Unavailable** generally means the integration is not connected to the Tesseract.
- **Unknown** means the integration is connected but the relevant value has not been received or is not currently available from the processor.
- Check the integration logs if the state does not recover after the next refresh.

### A Number control does not show a current value

The integration obtains the current tone-mapping values from the Tesseract status response. If that information is missing or cannot be parsed, the entity remains unknown rather than displaying a guessed default. Check the integration logs and confirm that the Tesseract API is responding.

### A tone-mapping adjustment is rejected

Confirm that the requested value is within the displayed range and follows the displayed step. The integration validates the request before sending it to the Tesseract. If a valid adjustment still fails, check the integration logs and confirm that the processor is reachable.

## Release workflow

Releases are produced by the single authoritative GitHub Actions workflow, **Release** (`.github/workflows/release.yml`). It accepts either:

- **Manual:** Actions → Release → Run workflow. Enter a stable version without the `v` prefix (for example `0.3.1`). The source defaults to `main`; an alternate branch or commit is accepted only when its commit is reachable from `main`.
- **Automatic:** Push a version tag such as `v0.3.1`. The tag's commit is used as the release source and must be reachable from `main`.

Both entry points resolve one exact source SHA, validate the matching versions in `pyproject.toml` and `driver.json`, and run the shared compile, unit-test, Ruff, and actionlint checks. They then build the ARM64 Remote package and checksum and build a multi-platform Docker image for `linux/amd64` and `linux/arm64`. All outputs are built from the same validated source SHA.

The Docker build is first pushed under a commit-specific staging tag (`build-<source-sha>`) and verified for its OCI version/revision metadata and exact platform set. This staging tag is not the versioned release tag or `latest`. If a matching staging image already exists after an interrupted run, it is verified and reused; a mismatched staging image is rejected. Only after both the ARM64 package and staging Docker image have passed verification does the manual workflow create the Git tag. The workflow then promotes the verified image digest to the versioned tag and `latest`, verifies both references, creates a draft GitHub Release, uploads the package and checksum without overwriting existing assets, verifies the uploaded files, and publishes the release.

The workflow uses read-only permissions by default. Only the Docker staging/promotion job receives GHCR write access, and only the final publishing job receives GitHub content write access. The publishing job serializes updates to `latest` and refuses to move it backwards based on the current image's source revision.

For a partial release, rerun the same version against the exact same source ref with **Resume existing** enabled. Existing tags must point to the selected source SHA, an existing GitHub Release must still be a draft, and existing staging/versioned images must match the expected metadata and digest. Existing release assets are retained; only missing assets are uploaded. A published release or mismatched object is never modified.

GitHub Releases and GHCR cannot be updated atomically. If a publishing stage fails, inspect the failed job and the existing tag, staging image, versioned image, `latest`, and draft release before retrying. Do not delete or move tags or overwrite published assets as a recovery shortcut. GitHub Actions concurrency allows one running and at most one pending job per concurrency group; a newer pending run can replace an older pending run, so a canceled waiting release must be deliberately rerun.

Ordinary pull-request, branch, and main-branch CI call the same reusable validation workflow. CI does not publish versioned Docker tags, `latest`, Git tags, or GitHub Releases.

## Support and community

- **GitHub Issues:** [Report a problem or request a feature](https://github.com/joemacjr92/uc-intg-tesseract/issues)
- **Source code and releases:** [joemacjr92/uc-intg-tesseract](https://github.com/joemacjr92/uc-intg-tesseract)
- **Unfolded Circle Community:** [Community forum](https://unfolded.community/)

When reporting an issue, include the integration version, installation method (Remote or Docker), a description of what you were doing, and relevant integration logs. Do not post passwords or other private network credentials.

## Credits

- **Unfolded Circle** — Remote platform and integration API.
- **Tesseract Video Processor** — device and HTTP API.
- **Community testers** — validation and feedback.

