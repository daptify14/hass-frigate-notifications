"""Android TV / Fire TV notification provider.

Produces overlay notifications with still images only.
Uses the separate "Notifications for Android TV" HA integration.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.helpers import entity_registry as er
from homeassistant.util import slugify

from ..const import NFANDROIDTV_DOMAIN
from ..media import STILL_URL_TEMPLATES, still_media_content_id
from ..message_builder import render_template
from .models import AndroidTvConfig, NotifyCall, RenderedNotification

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from ..config import AndroidTvOverlay
    from ..data import ProfileRuntime
    from ..models import Review

_SEND_MESSAGE = "send_message"
_DEFAULT_STILL = "snapshot_cropped"
# The entity action rejects any other color.
_BACKGROUND_COLORS = frozenset(
    {"grey", "black", "indigo", "green", "red", "cyan", "teal", "amber", "pink"}
)


def resolve_tv_entity(hass: HomeAssistant, notify_target: str) -> str | None:
    """Return the TV notify entity behind a profile's target, if there is one."""
    registry = er.async_get(hass)
    entity = registry.async_get(notify_target)
    if entity is not None and entity.platform == NFANDROIDTV_DOMAIN:
        return notify_target
    # The deprecated `notify.<name>` service is named after the TV's config entry title.
    service_name = notify_target.removeprefix("notify.")
    for entry in hass.config_entries.async_entries(NFANDROIDTV_DOMAIN):
        if slugify(entry.title) == service_name:
            return registry.async_get_entity_id("notify", NFANDROIDTV_DOMAIN, entry.entry_id)
    return None


class AndroidTvProvider:
    """Provider adapter for Android TV / Fire TV overlay notifications."""

    provider_id = "android_tv"

    def build_notify_call(
        self,
        hass: HomeAssistant,
        profile: ProfileRuntime,
        review: Review,
        rendered: RenderedNotification,
    ) -> NotifyCall:
        """Build a TV overlay NotifyCall (stills only, no actions)."""
        if not isinstance(profile.provider_config, AndroidTvConfig):
            msg = f"Expected AndroidTvConfig, got {type(profile.provider_config)}"
            raise TypeError(msg)
        tv = profile.get_phase(rendered.phase_name).tv
        still_kind = (
            rendered.media.still_kind
            if rendered.media.still_kind in STILL_URL_TEMPLATES
            else _DEFAULT_STILL
        )

        entity_id = resolve_tv_entity(hass, profile.notify_target)
        if entity_id is not None:
            return self._build_entity_call(entity_id, profile, rendered, tv, still_kind)
        return self._build_legacy_call(hass, profile, rendered, tv, still_kind)

    def _build_entity_call(
        self,
        entity_id: str,
        profile: ProfileRuntime,
        rendered: RenderedNotification,
        tv: AndroidTvOverlay,
        still_kind: str,
    ) -> NotifyCall:
        """Build a `nfandroidtv.send_message` call targeting the TV's notify entity."""
        data: dict[str, Any] = {
            "title": rendered.title,
            "message": rendered.message,
            "fontsize": tv.fontsize,
            "position": tv.position,
            "duration": {"seconds": tv.duration},
            "transparency": tv.transparency,
        }
        if tv.interrupt:
            data["interactive"] = True
        if tv.color in _BACKGROUND_COLORS:
            data["background_color"] = tv.color

        image = {
            "media_content_id": still_media_content_id(
                profile.entry_id,
                profile.profile_id,
                still_kind,
                rendered.attachment_ctx["detection_id"],
            ),
            "media_content_type": "image/jpeg",
        }
        target = {"entity_id": entity_id}
        return NotifyCall(
            domain=NFANDROIDTV_DOMAIN,
            service=_SEND_MESSAGE,
            service_data={**data, "image": image},
            target=target,
            without_media=NotifyCall(
                domain=NFANDROIDTV_DOMAIN,
                service=_SEND_MESSAGE,
                service_data=data,
                target=target,
            ),
        )

    def _build_legacy_call(
        self,
        hass: HomeAssistant,
        profile: ProfileRuntime,
        rendered: RenderedNotification,
        tv: AndroidTvOverlay,
        still_kind: str,
    ) -> NotifyCall:
        """Build a `notify.<name>` call for targets that are not a TV notify entity."""
        image_url = render_template(hass, STILL_URL_TEMPLATES[still_kind], rendered.attachment_ctx)
        data: dict[str, Any] = {
            "image": {"url": image_url},
            "fontsize": tv.fontsize,
            "position": tv.position,
            "duration": tv.duration,
            "transparency": tv.transparency,
            "interrupt": tv.interrupt,
            "timeout": tv.timeout,
        }
        if tv.color:
            data["color"] = tv.color

        return NotifyCall(
            service=profile.notify_target.removeprefix("notify."),
            service_data={
                "title": rendered.title,
                "message": rendered.message,
                "data": data,
            },
        )
