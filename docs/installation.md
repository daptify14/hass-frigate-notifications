# Installation

## Prerequisites

Before installing Notifications for Frigate, make sure you have:

1. **Home Assistant** 2026.11 or newer. On older versions (2025.6 and newer), v0.4.x is the last supported release and installs through HACS.
2. **Frigate NVR** v0.16.0 or newer (v0.17.0+ required for Generative AI summary notifications)
3. **MQTT** configured in Home Assistant and working for Frigate
4. **Frigate integration** v5.15.6 or newer installed and configured in Home Assistant (older releases use device registry calls that Home Assistant 2026.9 deprecates)
5. **iOS or Android Companion App** on your device (or Android TV / Fire TV integration for TV overlays)

> **Why MQTT matters:** this integration subscribes to Frigate review events from the `${topic_prefix}/reviews` MQTT topic (usually `frigate/reviews`).

## Install from the Marketplace (recommended)

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=daptify14&repository=hass-frigate-notifications&category=integration)

Click the badge above, or add manually:

1. Go to **Settings > Marketplace**
2. Select **Add from link** in the upper-right corner
3. Enter the repository URL, `https://github.com/daptify14/hass-frigate-notifications`, and select **Add**. The first time you add a repository by link, the Marketplace asks you to connect GitHub.
4. Open "Notifications for Frigate", select **Install**, and confirm the version
5. If a repair asks for a restart, restart Home Assistant

## Manual installation

1. Download the [latest release](https://github.com/daptify14/hass-frigate-notifications/releases) from GitHub
2. Extract and copy the `custom_components/frigate_notifications` directory into your Home Assistant `config/custom_components/` directory
3. Restart Home Assistant

## Setup

After installation and restart:

1. Go to Settings > Devices & Services (the Marketplace opens the setup page for you after installing)
2. Click "Add Integration"
3. Search for "Notifications for Frigate"
4. Select the Frigate instance to bind to (if you have multiple)
5. The integration is now active, proceed to [Getting started](getting-started.md) to create your first notification profile

> **Note:** The integration creates one config entry per Frigate instance. If you have multiple Frigate NVRs, add one entry per NVR.

## Removal

### Remove the integration

Settings > Devices & Services > Notifications for Frigate > three-dot menu > Delete.

### Uninstall the code

- **Marketplace**: open Notifications for Frigate in **Settings > Marketplace**, select the three-dot menu, then **Uninstall**
- **Manual**: delete the `custom_components/frigate_notifications` directory and restart HA

### What gets removed

Deleting the integration removes all associated devices, entities, config entry data, in-memory review state, and any active repair issues. MQTT subscriptions are cleaned up on unload. No files are written to disk beyond the HA config entry, so there is nothing else to clean up.
