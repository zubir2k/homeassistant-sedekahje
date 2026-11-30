"""Button platform for Sedekah Je."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SedekahJeConfigEntry
from .coordinator import SedekahJeDataUpdateCoordinator
from .entity import SedekahJeEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SedekahJeConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Sedekah Je button entities."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            SedekahJeNextRandomButton(coordinator),
            SedekahJeSendJumaatButton(coordinator),
        ]
    )


class SedekahJeNextRandomButton(SedekahJeEntity, ButtonEntity):
    """Button to cycle to a new random Sedekah.je institution."""

    _attr_translation_key = "next_random"

    def __init__(self, coordinator: SedekahJeDataUpdateCoordinator) -> None:
        super().__init__(coordinator, "next_random")

    async def async_press(self) -> None:
        """Fetch a new random institution."""
        await self.coordinator.async_refresh_random()


class SedekahJeSendJumaatButton(SedekahJeEntity, ButtonEntity):
    """Button to send a Sedekah Jumaat persistent notification now."""

    _attr_translation_key = "send_jumaat_reminder"

    def __init__(self, coordinator: SedekahJeDataUpdateCoordinator) -> None:
        super().__init__(coordinator, "send_jumaat_reminder")

    async def async_press(self) -> None:
        """Send the persistent notification with a fresh random QR."""
        await self.coordinator.async_send_jumaat_notification(refresh=True)
