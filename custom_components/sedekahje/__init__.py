"""The Sedekah Je integration."""
from __future__ import annotations

from datetime import datetime
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_time_change

from .card_registration import async_register_card
from .const import (
    CONF_JUMAAT_REMINDER,
    CONF_JUMAAT_TIME,
    DEFAULT_JUMAAT_REMINDER,
    DEFAULT_JUMAAT_TIME,
)
from .coordinator import SedekahJeDataUpdateCoordinator
from .http_views import async_register_views
from .services import async_register_services, async_unregister_services

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BUTTON,
    Platform.IMAGE,
    Platform.SENSOR,
]

type SedekahJeConfigEntry = ConfigEntry[SedekahJeDataUpdateCoordinator]


def _parse_time_hms(time_str: str) -> tuple[int, int, int]:
    parts = (time_str or DEFAULT_JUMAAT_TIME).split(":")
    try:
        hour = int(parts[0])
        minute = int(parts[1]) if len(parts) > 1 else 0
        second = int(parts[2]) if len(parts) > 2 else 0
    except (ValueError, IndexError):
        return (12, 0, 0)
    return (
        max(0, min(23, hour)),
        max(0, min(59, minute)),
        max(0, min(59, second)),
    )


async def async_setup_entry(
    hass: HomeAssistant, entry: SedekahJeConfigEntry
) -> bool:
    """Set up Sedekah Je from a config entry."""
    coordinator = SedekahJeDataUpdateCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    async_register_services(hass)
    async_register_views(hass)
    await async_register_card(hass)

    jumaat_enabled = entry.options.get(
        CONF_JUMAAT_REMINDER,
        entry.data.get(CONF_JUMAAT_REMINDER, DEFAULT_JUMAAT_REMINDER),
    )
    if jumaat_enabled:
        time_str = str(
            entry.options.get(
                CONF_JUMAAT_TIME,
                entry.data.get(CONF_JUMAAT_TIME, DEFAULT_JUMAAT_TIME),
            )
        )
        hour, minute, second = _parse_time_hms(time_str)

        async def _friday_reminder_callback(now: datetime) -> None:
            # Python weekday(): Monday=0 .. Friday=4 .. Sunday=6
            if now.weekday() != 4:
                return
            _LOGGER.debug("Sending scheduled Sedekah Jumaat persistent notification")
            await coordinator.async_send_jumaat_notification(refresh=True)

        entry.async_on_unload(
            async_track_time_change(
                hass,
                _friday_reminder_callback,
                hour=hour,
                minute=minute,
                second=second,
            )
        )

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(
    hass: HomeAssistant, entry: SedekahJeConfigEntry
) -> None:
    """Reload integration when options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(
    hass: HomeAssistant, entry: SedekahJeConfigEntry
) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok and not hass.config_entries.async_loaded_entries(entry.domain):
        async_unregister_services(hass)
    return unload_ok
