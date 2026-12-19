# Android TV / Fire TV

Android TV uses the separate [Notifications for Android TV](https://www.home-assistant.io/integrations/nfandroidtv/) integration (not the Companion App). Notifications appear as a screen overlay.

## Notify target

Pick the TV's notify entity (for example `notify.living_room_tv`) as the profile's notify service.

Overlays are sent with the `nfandroidtv.send_message` action on that entity. Profiles that still store the TV's older `notify.<name>` service need no changes: the service is matched to the TV's notify entity, so Home Assistant no longer raises its "deprecated action" repair for these profiles. Targets that are not a TV notify entity, such as a notify group, keep using the `notify.<name>` service, which Home Assistant removes in 2027.5.

## Settings

| Setting | Description | Default |
| --------- | ------------- | --------- |
| **Position** | Overlay position on screen. | `bottom-right` |
| **Font size** | Text size. | `medium` |
| **Duration** | How long the overlay stays visible (seconds). | `5` |
| **Transparency** | Overlay background transparency. | `0%` |
| **Interrupt** | Whether to interrupt current playback. | Off |
| **Timeout** | Provider timeout (seconds). Only used with the `notify.<name>` service. | `30` |
| **Color** | Overlay background color: `grey`, `black`, `indigo`, `green`, `red`, `cyan`, `teal`, `amber`, or `pink`. Other values are ignored. | (none) |

## Limitations

- **Still images only** -- GIF and video attachments fall back to a cropped snapshot. The Android TV integration does not support animated media.
- **No action buttons** -- TV overlays cannot display interactive actions.
- **No grouping or tagging** -- each notification is an independent overlay; there's no notification history or stacking.

## Images

The TV notify entity takes images from Home Assistant media sources rather than URLs, so this integration provides one for review stills. It shows up as an empty **Notifications for Frigate** entry in the media browser; there is nothing to browse. If a still cannot be fetched (for example, Frigate has no snapshot for the detection), the overlay is sent with text only.
