"""Base entity for Sedekah Je."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SedekahJeDataUpdateCoordinator


class SedekahJeEntity(CoordinatorEntity[SedekahJeDataUpdateCoordinator]):
    """Base entity shared by all Sedekah Je platforms."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SedekahJeDataUpdateCoordinator,
        unique_suffix: str,
    ) -> None:
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_{unique_suffix}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Sedekah Je",
            manufacturer="Sedekah.je",
            model="Malaysian Sedekah QR Directory",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://sedekah.je",
        )
