# Tesseract Video Processor Integration for Unfolded Circle

Connect a Monoprice Tesseract Video Processor to an Unfolded Circle Remote to monitor video playback and signal information, and adjust the processor's tone-mapping settings.

## Features

### Playback and video signal monitoring

The integration provides 22 sensors covering:

- Playback state, source, HDR format, output mode, aspect ratio, resolution and frame rate.
- Dynamic tone mapping, ALLM, pause and watching status.
- Input resolution, frame rate, codec, HDR format, colour and gamut.
- HDMI output mode, output format, signal, colour and gamut.

Playback information is updated from the Tesseract event API. Input and output signal information is refreshed independently.

### Tone-mapping controls

Six Number entities let you read and adjust the Tesseract's picture settings directly from the Remote:

| Control | Range | Step |
|---|---:|---:|
| Brightness | -5 to +5 | 1 |
| Punch | -5 to +5 | 1 |
| Highlights | -5 to +5 | 1 |
| Highlight Colour | -5 to +5 | 1 |
| Shadows | -5 to +5 | 1 |
| Depth | 0 to 5 | 0.5 |

The integration reads the current values and supported limits from the processor. Slider changes and increment/decrement commands are sent to the Tesseract as explicit setting updates.

## Requirements

- An Unfolded Circle Remote running Core API **0.22.0 or newer**.
- A Monoprice Tesseract Video Processor with its network API enabled.
- Network connectivity from the Remote or integration host to the Tesseract.
- The Tesseract's IP address or hostname and HTTP API port (default: **8090**).

## Installation

### Unfolded Circle Remote

1. Download the ARM64 remote-install archive from the [Releases](https://github.com/joemacjr92/uc-intg-tesseract/releases) page.
2. Install the integration using the Remote's integration installation interface.
3. Add the **Tesseract VP** integration.
4. Enter a device name, the Tesseract IP address or hostname, and its HTTP port.
5. Complete setup. The integration checks the connection before saving it.

### Docker

The release workflow publishes a multi-platform Docker image to GitHub Container Registry:

```sh
docker pull ghcr.io/joemacjr92/uc-intg-tesseract:latest
```

Run the container on a host that can communicate with both the Unfolded Circle Remote and the Tesseract. Persist `/config` so the integration configuration survives container replacement.

```sh
docker run -d \
  --name uc-intg-tesseract \
  --restart unless-stopped \
  --network host \
  -v uc-intg-tesseract-config:/config \
  ghcr.io/joemacjr92/uc-intg-tesseract:latest
```

For a version-pinned deployment, replace `latest` with a release tag such as `v0.1.0`.

## Configuration

During setup, provide:

- **Device name** — the name displayed for the Tesseract entities.
- **IP address or hostname** — the network address of the Tesseract.
- **HTTP port** — the Tesseract API port; defaults to `8090`.

The integration creates the sensors and tone-mapping controls automatically after a successful connection.

## Notes and limitations

- The Load Profile selector is not exposed to the Remote in this release.
- The integration does not automatically change picture settings. Changes are made only when you operate one of the six Number entities.
- If the Tesseract is disconnected or a value is unavailable, the corresponding entities report unavailable or unknown state until fresh data is received.
- The API port must be reachable from the machine or Remote running the integration.

## Support

For issues, questions, or feature requests, use the [GitHub issue tracker](https://github.com/joemacjr92/uc-intg-tesseract/issues).
