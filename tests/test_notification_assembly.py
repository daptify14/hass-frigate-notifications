"""Tests for the extracted assemble_notification and deliver_notification functions."""

from homeassistant.components.media_source import Unresolvable
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant.common import async_mock_service

from custom_components.frigate_notifications.config import PhaseContent
from custom_components.frigate_notifications.dispatcher import (
    assemble_notification,
    deliver_notification,
)
from custom_components.frigate_notifications.enums import Lifecycle, Phase, Provider
from custom_components.frigate_notifications.models import ReviewState
from custom_components.frigate_notifications.providers.models import AndroidTvConfig

from .factories import make_dispatch_request, make_genai, make_phase, make_profile, make_review


class TestAssembleNotification:
    async def test_assemble_basic_fields_populated(self, hass: HomeAssistant) -> None:
        """Basic assembly produces a RenderedNotification with all fields set."""
        rendered = assemble_notification(make_dispatch_request(hass))
        assert rendered.title
        assert rendered.message
        assert rendered.phase_name == Phase.INITIAL
        assert rendered.critical is False
        assert rendered.alert_once_silent is False
        assert rendered.ctx
        assert "detection_id" in rendered.attachment_ctx
        assert "access_token" in rendered.action_ctx

    @pytest.mark.parametrize(
        ("threat_level", "prefixes", "expected_start", "must_not_start"),
        [
            (3, {0: "Info", 2: "ALERT"}, "ALERT ", None),
            (1, {0: "Info", 2: "ALERT"}, "Info ", "ALERT"),
            (0, {1: "!", 2: "!!"}, None, "!"),
            (2, {1: "! ", 2: "!! "}, "!! ", "!!  "),
        ],
        ids=["high-selects-highest", "low-selects-lower", "zero-no-prefix", "trailing-space-ok"],
    )
    async def test_assemble_genai_title_prefix_threshold(
        self,
        hass: HomeAssistant,
        threat_level: int,
        prefixes: dict[int, str],
        expected_start: str | None,
        must_not_start: str | None,
    ) -> None:
        """GenAI title prefix selects by threshold and normalizes spacing."""
        rendered = assemble_notification(
            make_dispatch_request(
                hass,
                profile=make_profile(title_genai_prefixes=prefixes),
                review=make_review(genai=make_genai(threat_level=threat_level)),
                phase=Phase.GENAI,
                lifecycle=Lifecycle.GENAI,
                is_genai=True,
                is_initial=False,
            )
        )
        if expected_start:
            assert rendered.title.startswith(expected_start)
        if must_not_start:
            assert not rendered.title.startswith(must_not_start)

    async def test_assemble_genai_prefix_skipped_when_disabled(self, hass: HomeAssistant) -> None:
        """GenAI prefix is not applied when title_prefix_enabled is False."""
        rendered = assemble_notification(
            make_dispatch_request(
                hass,
                profile=make_profile(title_genai_prefixes={0: "ALERT"}),
                review=make_review(genai=make_genai(threat_level=5)),
                phase_config=make_phase(content=PhaseContent(title_prefix_enabled=False)),
                phase=Phase.GENAI,
                lifecycle=Lifecycle.GENAI,
                is_genai=True,
                is_initial=False,
            )
        )
        assert not rendered.title.startswith("ALERT ")

    async def test_assemble_phase_tap_override_wins(self, hass: HomeAssistant) -> None:
        """A phase tap override replaces the profile tap for that phase only."""
        profile = make_profile(tap_action={"preset": "custom_url", "uri": "/cams/live"})
        end_phase = make_phase(tap_action={"preset": "view_snapshot"})

        inherited = assemble_notification(make_dispatch_request(hass, profile=profile))
        overridden = assemble_notification(
            make_dispatch_request(
                hass,
                profile=profile,
                phase=Phase.END,
                phase_config=end_phase,
                lifecycle=Lifecycle.END,
                is_initial=False,
            )
        )
        assert inherited.click_url == "/cams/live"
        assert overridden.click_url.endswith("/snapshot.jpg?bbox=0&crop=0")

    async def test_assemble_alert_once_silent_on_subsequent(self, hass: HomeAssistant) -> None:
        """Alert-once marks subsequent non-critical dispatches as silent."""
        rendered = assemble_notification(
            make_dispatch_request(
                hass,
                profile=make_profile(alert_once=True),
                review_state=ReviewState(initial_sent=True),
                is_initial=False,
                phase=Phase.UPDATE,
                lifecycle=Lifecycle.UPDATE,
            )
        )
        assert rendered.alert_once_silent is True

    async def test_assemble_alert_once_not_silent_on_initial(self, hass: HomeAssistant) -> None:
        """Alert-once does not silence the initial dispatch."""
        rendered = assemble_notification(
            make_dispatch_request(
                hass,
                profile=make_profile(alert_once=True),
                review_state=ReviewState(initial_sent=False),
                is_initial=True,
            )
        )
        assert rendered.alert_once_silent is False


class TestDeliverNotification:
    async def test_deliver_calls_service(self, hass: HomeAssistant) -> None:
        """Successful delivery calls the HA notify service."""
        notify_calls = async_mock_service(hass, "notify", "mobile_app_test_phone")
        req = make_dispatch_request(hass)
        rendered = assemble_notification(req)
        result = await deliver_notification(hass, req.profile, req.review, rendered)
        assert result is True
        assert len(notify_calls) == 1

    async def test_deliver_no_target_returns_false(
        self, hass: HomeAssistant, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Empty notify_target returns False and logs a warning."""
        req = make_dispatch_request(hass, profile=make_profile(notify_target=""))
        rendered = assemble_notification(req)
        result = await deliver_notification(hass, req.profile, req.review, rendered)
        assert result is False
        assert "No notify target" in caplog.text

    async def test_deliver_unresolvable_media_retries_without_it(self, hass: HomeAssistant) -> None:
        """A TV notification whose still cannot be fetched is still delivered, text only."""
        calls: list[ServiceCall] = []

        async def send_message(call: ServiceCall) -> None:
            calls.append(call)
            if "image" in call.data:
                msg = "Could not fetch review still"
                raise Unresolvable(msg)

        hass.services.async_register("nfandroidtv", "send_message", send_message)
        entity_id = (
            er.async_get(hass)
            .async_get_or_create("notify", "nfandroidtv", "tv_entry", suggested_object_id="tv")
            .entity_id
        )
        profile = make_profile(
            notify_target=entity_id,
            provider=Provider.ANDROID_TV,
            provider_config=AndroidTvConfig(),
        )
        req = make_dispatch_request(hass, profile=profile)

        result = await deliver_notification(hass, profile, req.review, assemble_notification(req))

        assert result is True
        assert ["image" in call.data for call in calls] == [True, False]
        assert calls[1].data["message"] == calls[0].data["message"]

    async def test_deliver_unresolvable_without_fallback_raises(self, hass: HomeAssistant) -> None:
        """Providers that offer no media-free call surface the failure."""

        async def notify(call: ServiceCall) -> None:
            msg = "Media gone"
            raise Unresolvable(msg)

        hass.services.async_register("notify", "mobile_app_test_phone", notify)
        req = make_dispatch_request(hass)

        with pytest.raises(Unresolvable):
            await deliver_notification(hass, req.profile, req.review, assemble_notification(req))
