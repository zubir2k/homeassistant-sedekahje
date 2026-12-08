"""Sensor platform for Sedekah Je."""
from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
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
    """Set up Sedekah Je sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            SedekahJeFeaturedSensor(coordinator),
            SedekahJeTotalSensor(coordinator),
            SedekahJeNearestSensor(coordinator),
        ]
    )


class SedekahJeFeaturedSensor(SedekahJeEntity, SensorEntity):
    """Sensor representing the currently featured random institution."""

    _attr_translation_key = "featured_institution"
    _unrecorded_attributes = frozenset({"qr_image", "qr_content", "url", "supported_payment"})

    def __init__(self, coordinator: SedekahJeDataUpdateCoordinator) -> None:
        super().__init__(coordinator, "featured_institution")

    @property
    def native_value(self) -> str | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.institution.name

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if self.coordinator.data is None:
            return {}
        inst = self.coordinator.data.institution
        return {
            "id": inst.id,
            "category": inst.category,
            "city": inst.city,
            "state": inst.state,
            "supported_payment": inst.supported_payment,
            "latitude": inst.latitude,
            "longitude": inst.longitude,
            "url": inst.url,
            "qr_image": inst.qr_image,
            "qr_content": inst.qr_content,
        }


class SedekahJeTotalSensor(SedekahJeEntity, SensorEntity):
    """Sensor reporting total institutions indexed on Sedekah.je."""

    _attr_translation_key = "total_institutions"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: SedekahJeDataUpdateCoordinator) -> None:
        super().__init__(coordinator, "total_institutions")

    @property
    def native_value(self) -> int | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.total_count

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if self.coordinator.data is None:
            return {}
        return dict(self.coordinator.data.category_counts)


class SedekahJeNearestSensor(SedekahJeEntity, SensorEntity):
    """Sensor reporting the nearest Sedekah.je institution to Home."""

    _attr_translation_key = "nearest_institution"
    _unrecorded_attributes = frozenset({"top_5", "url", "supported_payment"})

    def __init__(self, coordinator: SedekahJeDataUpdateCoordinator) -> None:
        super().__init__(coordinator, "nearest_institution")

    @property
    def native_value(self) -> str | None:
        if self.coordinator.data is None or not self.coordinator.data.nearest:
            return None
        return self.coordinator.data.nearest[0].name

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if self.coordinator.data is None or not self.coordinator.data.nearest:
            return {}
        top = self.coordinator.data.nearest[0]
        return {
            "tracked_entity": self.coordinator.configured_entity_id,
            "distance_km": top.distance_km,
            "category": top.category,
            "city": top.city,
            "state": top.state,
            "latitude": top.latitude,
            "longitude": top.longitude,
            "supported_payment": top.supported_payment,
            "url": top.url,
            "top_5": [
                {
                    "id": item.id,
                    "name": item.name,
                    "category": item.category,
                    "city": item.city,
                    "state": item.state,
                    "distance_km": item.distance_km,
                    "latitude": item.latitude,
                    "longitude": item.longitude,
                    "supported_payment": item.supported_payment,
                    "qr_content": item.qr_content,
                    "qr_image": item.qr_image,
                    "url": item.url,
                }
                for item in self.coordinator.data.nearest
            ],
        }
