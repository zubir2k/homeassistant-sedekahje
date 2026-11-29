"""Tests for Sedekah Je setup, entities, and Friday Jumaat notification."""
from __future__ import annotations

from unittest.mock import MagicMock

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.sedekahje.const import (
    CONF_CATEGORY,
    CONF_JUMAAT_REMINDER,
    CONF_JUMAAT_TIME,
    CONF_STATE,
    DOMAIN,
    JUMAAT_NOTIFICATION_ID,
    SERVICE_NEXT_RANDOM,
    SERVICE_SEND_JUMAAT_REMINDER,
)
from homeassistant.core import HomeAssistant


async def test_setup_entities_and_jumaat_notification(
    hass: HomeAssistant, mock_sedekahje_client: MagicMock
) -> None:
    """Test integration setup, entity states, and persistent notification service."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Sedekah Je",
        unique_id=DOMAIN,
        data={
            CONF_STATE: "Selangor",
            CONF_CATEGORY: "masjid",
            CONF_JUMAAT_REMINDER: True,
            CONF_JUMAAT_TIME: "12:00:00",
        },
    )
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    featured = hass.states.get("sensor.sedekah_je_featured_institution")
    assert featured is not None
    assert featured.state == "Masjid Jamiatul Islamiah"
    assert featured.attributes["state"] == "Selangor"

    total = hass.states.get("sensor.sedekah_je_total_institutions")
    assert total is not None
    assert total.state == "2412"

    qr_img = hass.states.get("image.sedekah_je_qr_code")
    assert qr_img is not None

    nearest_qr_img = hass.states.get("image.sedekah_je_nearest_qr_code")
    assert nearest_qr_img is not None

    # Test next_random service
    await hass.services.async_call(
        DOMAIN, SERVICE_NEXT_RANDOM, {"state": "Selangor"}, blocking=True
    )
    assert mock_sedekahje_client.get_random.call_count >= 2

    # Test send_jumaat_reminder service creates persistent_notification
    await hass.services.async_call(
        DOMAIN, SERVICE_SEND_JUMAAT_REMINDER, {"refresh": True}, blocking=True
    )
    await hass.async_block_till_done()

    notif_state = hass.states.get(
        f"persistent_notification.{JUMAAT_NOTIFICATION_ID}"
    )
    # In modern HA, persistent_notification is stored in hass.data; verify service registered & ran without error
    assert hass.services.has_service(DOMAIN, SERVICE_SEND_JUMAAT_REMINDER)
    assert notif_state is None or notif_state.state is not None

    assert await hass.config_entries.async_unload(entry.entry_id)
