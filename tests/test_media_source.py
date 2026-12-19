"""Tests for the review still media source."""

from homeassistant.components import media_source
from homeassistant.components.media_source import MediaSourceItem, Unresolvable
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.frigate_notifications.const import DOMAIN
from custom_components.frigate_notifications.media import still_media_content_id
from custom_components.frigate_notifications.media_source import ReviewStillMediaSource

from .conftest import get_profile_subentry_id, setup_integration

pytestmark = pytest.mark.usefixtures("mqtt_mock_no_linger")

DETECTION_ID = "1718000000.123456-abc123"


def _item(hass: HomeAssistant, identifier: str) -> MediaSourceItem:
    return MediaSourceItem(hass, DOMAIN, identifier, None)


def _identifier(entry: MockConfigEntry, *, kind: str = "snapshot_cropped") -> str:
    content_id = still_media_content_id(
        entry.entry_id, get_profile_subentry_id(entry), kind, DETECTION_ID
    )
    return content_id.removeprefix(f"media-source://{DOMAIN}/")


def _profile_base_url(entry: MockConfigEntry) -> str:
    profiles = entry.runtime_data.dispatcher.runtime_config.profiles
    return str(next(iter(profiles.values()))[0].base_url)


class TestReviewStillMediaSource:
    async def test_get_media_image_fetches_still_through_proxy(
        self,
        hass: HomeAssistant,
        mock_config_entry: MockConfigEntry,
        aioclient_mock: AiohttpClientMocker,
    ) -> None:
        """Home Assistant resolves a still's media id to the image bytes behind it."""
        assert await async_setup_component(hass, "media_source", {})
        await setup_integration(hass, mock_config_entry)
        url = (
            f"{_profile_base_url(mock_config_entry)}/api/frigate/notifications/"
            f"{DETECTION_ID}/snapshot.jpg?bbox=0&crop=1"
        )
        aioclient_mock.get(url, content=b"jpeg-bytes", headers={"Content-Type": "image/jpeg"})
        content_id = still_media_content_id(
            mock_config_entry.entry_id,
            get_profile_subentry_id(mock_config_entry),
            "snapshot_cropped",
            DETECTION_ID,
        )

        image = await media_source.async_get_media_image(hass, content_id)

        assert image is not None
        assert (image.content, image.mime_type) == (b"jpeg-bytes", "image/jpeg")

    async def test_get_media_image_upstream_error_is_unresolvable(
        self,
        hass: HomeAssistant,
        mock_config_entry: MockConfigEntry,
        aioclient_mock: AiohttpClientMocker,
    ) -> None:
        await setup_integration(hass, mock_config_entry)
        url = (
            f"{_profile_base_url(mock_config_entry)}/api/frigate/notifications/"
            f"{DETECTION_ID}/thumbnail.jpg"
        )
        aioclient_mock.get(url, status=404)

        with pytest.raises(Unresolvable, match="Could not fetch review still"):
            await ReviewStillMediaSource(hass).async_get_media_image(
                _item(hass, _identifier(mock_config_entry, kind="thumbnail"))
            )

    @pytest.mark.parametrize(
        "identifier",
        [
            "",
            "{entry}/{profile}/snapshot_cropped",
            "{entry}/other_profile/snapshot_cropped/{detection}",
            "other_entry/{profile}/snapshot_cropped/{detection}",
            "{entry}/{profile}/review_gif/{detection}",
            "{entry}/{profile}/snapshot_cropped/..",
            "{entry}/{profile}/snapshot_cropped/1718000000.1-abc?x=1",
        ],
        ids=[
            "missing",
            "too-few-parts",
            "unknown-profile",
            "unknown-entry",
            "not-a-still",
            "path-traversal",
            "query-injection",
        ],
    )
    async def test_get_media_image_rejects_unknown_identifiers(
        self,
        hass: HomeAssistant,
        mock_config_entry: MockConfigEntry,
        aioclient_mock: AiohttpClientMocker,
        identifier: str,
    ) -> None:
        """Only stills of loaded profiles are fetched; nothing else reaches the network."""
        await setup_integration(hass, mock_config_entry)
        identifier = identifier.format(
            entry=mock_config_entry.entry_id,
            profile=get_profile_subentry_id(mock_config_entry),
            detection=DETECTION_ID,
        )

        with pytest.raises(Unresolvable, match="Unknown review still"):
            await ReviewStillMediaSource(hass).async_get_media_image(_item(hass, identifier))
        assert aioclient_mock.call_count == 0

    async def test_resolve_media_is_unresolvable(self, hass: HomeAssistant) -> None:
        with pytest.raises(Unresolvable):
            await ReviewStillMediaSource(hass).async_resolve_media(_item(hass, "a/b/c/d"))

    async def test_browse_media_is_empty(self, hass: HomeAssistant) -> None:
        browse = await ReviewStillMediaSource(hass).async_browse_media(_item(hass, ""))
        assert browse.children == []
        assert browse.can_play is False
