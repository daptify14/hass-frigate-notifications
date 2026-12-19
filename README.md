# Notifications for Frigate

<!-- ha-marketplace:exclude-start -->

[![CI](https://github.com/daptify14/hass-frigate-notifications/actions/workflows/ci.yml/badge.svg)](https://github.com/daptify14/hass-frigate-notifications/actions/workflows/ci.yml) [![codecov](https://codecov.io/gh/daptify14/hass-frigate-notifications/graph/badge.svg)](https://codecov.io/gh/daptify14/hass-frigate-notifications) [![Docs](https://img.shields.io/badge/docs-mkdocs-blue)](https://daptify14.github.io/hass-frigate-notifications/)

<!-- ha-marketplace:exclude-end -->

A Home Assistant integration that delivers dynamic push notifications from [Frigate NVR](https://frigate.video) reviews to iOS, Android, and Android TV devices.

Extends the [Frigate integration](https://github.com/blakeblackshear/frigate-hass-integration). Set up notification profiles from built-in presets or customize everything through UI-based configuration flows.

**[Read the full documentation →](https://daptify14.github.io/hass-frigate-notifications/)**

## Features

- 4-phase notification lifecycle: initial alert, update, end-of-review, and optional GenAI summary
- Advanced filtering: zone, object type, sublabel, time of day, presence, entity state, and more
- Rich media: thumbnails, snapshots, event/review animated GIFs, video clips, or iOS live view attached per phase
- Template engine: 40+ context variables for messages, titles, action buttons, and tap behaviors
- Notification profiles for single or multi-camera setups
- Per-profile entities (switches, sensors, buttons) and repair issues for control and diagnostics
- Detects Generative AI support, trained faces, and known plates from your Frigate config

## Requirements

- Home Assistant 2026.11 or newer (v0.4.x is the last release for older versions, back to 2025.6)
- Frigate NVR v0.16.0+ (v0.17.0+ for Generative AI summaries)
- MQTT configured in Home Assistant
- [Frigate integration](https://github.com/blakeblackshear/frigate-hass-integration) v5.15.6 or newer installed in Home Assistant
- iOS or Android Companion App (or Android TV / Fire TV integration for TV overlays)

<!-- ha-marketplace:exclude-start -->

## Installation

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=daptify14&repository=hass-frigate-notifications&category=integration)

Click the badge above, or add manually:

1. Go to **Settings → Marketplace** and select **Add from link** in the upper-right corner
2. Enter `https://github.com/daptify14/hass-frigate-notifications` and select **Add** (the Marketplace asks you to connect GitHub the first time)
3. Open "Notifications for Frigate" and select **Install**
4. Restart Home Assistant if a repair asks for it
5. Set up "Notifications for Frigate" on the page that opens, or later under **Settings → Devices & services → Add integration**

### Manual installation

1. Download the [latest release](https://github.com/daptify14/hass-frigate-notifications/releases) from GitHub
2. Copy `custom_components/frigate_notifications` into your HA `config/custom_components/` directory
3. Restart Home Assistant

See the [full installation guide](https://daptify14.github.io/hass-frigate-notifications/installation/) for details.

## Development

Requires [Python 3.14+](https://www.python.org/downloads/) and [uv](https://docs.astral.sh/uv/). [Just](https://github.com/casey/just) provides recipe shortcuts but isn't required — the underlying commands (`uv run pytest`, `uv run ruff check`, etc.) work directly. Optionally use the included devcontainer.

```sh
scripts/setup.sh          # install deps + pre-commit hooks (or: uv sync && uv run prek install)
just check                # lint, format, typecheck, test (95% coverage gate)
just up                   # start dev stack: HA, Frigate, MQTT, webhook catcher (docker compose)
just simulate             # send a test review lifecycle via MQTT (or use the VS Code "Test Notify" task for interactive picks)
```

Copy `.env.example` to `.env` to override versions. See `just --list` for all recipes.

<!-- ha-marketplace:exclude-end -->

## Acknowledgments

Inspired by [SgtBatten's Frigate Notification Blueprint](https://github.com/SgtBatten/HA_blueprints).

## License

MIT
