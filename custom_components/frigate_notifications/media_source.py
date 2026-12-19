"""Media source serving review stills to integrations that take media instead of URLs."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, override

import aiohttp
from homeassistant.components.media_player import MediaClass
from homeassistant.components.media_source import (
    BrowseMediaSource,
    MediaImage,
    MediaSource,
    MediaSourceItem,
    Unresolvable,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN
from .media import STILL_URL_TEMPLATES
from .message_builder import render_template

if TYPE_CHECKING:
    from homeassistant.components.media_source import PlayMedia
    from homeassistant.core import HomeAssistant

    from .data import ProfileRuntime

_FETCH_TIMEOUT = aiohttp.ClientTimeout(total=10)
_IDENTIFIER_PARTS = 4
# Frigate detection id, e.g. "1718000000.123456-abc123".
_DETECTION_ID = re.compile(r"\d+\.\d+-[a-z0-9]+")


async def async_get_media_source(hass: HomeAssistant) -> ReviewStillMediaSource:
    """Set up the review still media source."""
    return ReviewStillMediaSource(hass)


class ReviewStillMediaSource(MediaSource):
    """Serve the stills notification profiles attach, as image bytes."""

    name = "Notifications for Frigate"

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the media source."""
        super().__init__(DOMAIN)
        self.hass = hass

    @override
    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        """Reject playback; stills are only served as images."""
        msg = "Review stills are only available as images"
        raise Unresolvable(msg)

    @override
    async def async_browse_media(self, item: MediaSourceItem) -> BrowseMediaSource:
        """Return an empty listing; stills are not browsable."""
        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=None,
            media_class=MediaClass.DIRECTORY,
            media_content_type="",
            title=self.name,
            can_play=False,
            can_expand=True,
            children=[],
        )

    @override
    async def async_get_media_image(self, item: MediaSourceItem) -> MediaImage:
        """Fetch a still through the Frigate notification proxy."""
        url = self._still_url(item.identifier)
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(url, timeout=_FETCH_TIMEOUT) as response:
                response.raise_for_status()
                return MediaImage(await response.read(), response.content_type)
        except (aiohttp.ClientError, TimeoutError) as err:
            msg = f"Could not fetch review still: {err}"
            raise Unresolvable(msg) from err

    def _still_url(self, identifier: str) -> str:
        """Build the proxy URL for a `<entry>/<profile>/<kind>/<detection>` identifier."""
        parts = identifier.split("/")
        if len(parts) != _IDENTIFIER_PARTS:
            msg = "Unknown review still"
            raise Unresolvable(msg)
        entry_id, profile_id, kind, detection_id = parts
        profile = self._find_profile(entry_id, profile_id)
        if (
            profile is None
            or kind not in STILL_URL_TEMPLATES
            or not _DETECTION_ID.fullmatch(detection_id)
        ):
            msg = "Unknown review still"
            raise Unresolvable(msg)
        return render_template(
            self.hass,
            STILL_URL_TEMPLATES[kind],
            {
                "base_url": profile.base_url,
                "client_id": profile.client_id,
                "detection_id": detection_id,
            },
        )

    def _find_profile(self, entry_id: str, profile_id: str) -> ProfileRuntime | None:
        """Return the loaded profile an identifier names."""
        entry = self.hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN or entry.state is not ConfigEntryState.LOADED:
            return None
        runtime_config = entry.runtime_data.dispatcher.runtime_config
        return next(
            (
                profile
                for profiles in runtime_config.profiles.values()
                for profile in profiles
                if profile.profile_id == profile_id
            ),
            None,
        )
