"""Image platform for Sedekah Je QR code."""
from __future__ import annotations

from datetime import datetime

from homeassistant.components.image import ImageEntity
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
    """Set up the Sedekah Je QR image entities."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            SedekahJeQrImageEntity(hass, coordinator),
            SedekahJeNearestQrImageEntity(hass, coordinator),
        ]
    )


class SedekahJeQrImageEntity(SedekahJeEntity, ImageEntity):
    """Image entity rendering the featured institution's DuitNow QR code."""

    _attr_translation_key = "qr_code"
    _attr_content_type = "image/png"

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: SedekahJeDataUpdateCoordinator,
    ) -> None:
        SedekahJeEntity.__init__(self, coordinator, "qr_code")
        ImageEntity.__init__(self, hass)

    @property
    def image_last_updated(self) -> datetime | None:
        """Return timestamp of the latest QR update."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.last_updated

    async def async_image(self) -> bytes | None:
        """Return PNG bytes for the current institution's QR code."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.qr_png


class SedekahJeNearestQrImageEntity(SedekahJeEntity, ImageEntity):
    """Image entity rendering the nearest institution's DuitNow QR code."""

    _attr_translation_key = "nearest_qr_code"
    _attr_content_type = "image/png"

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: SedekahJeDataUpdateCoordinator,
    ) -> None:
        SedekahJeEntity.__init__(self, coordinator, "nearest_qr_code")
        ImageEntity.__init__(self, hass)

    @property
    def image_last_updated(self) -> datetime | None:
        """Return timestamp of the latest update."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.last_updated

    async def async_image(self) -> bytes | None:
        """Return PNG bytes for the nearest institution's QR code."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.nearest_qr_png
