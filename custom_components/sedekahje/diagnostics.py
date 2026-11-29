"""Diagnostics support for Sedekah Je."""
from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.core import HomeAssistant

from . import SedekahJeConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SedekahJeConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    data = coordinator.data
    return {
        "entry": {
            "data": dict(entry.data),
            "options": dict(entry.options),
        },
        "coordinator": {
            "last_updated": data.last_updated.isoformat() if data else None,
            "total_count": data.total_count if data else None,
            "category_counts": data.category_counts if data else None,
            "featured_institution": asdict(data.institution) if data else None,
            "has_qr_png": bool(data and data.qr_png),
            "nearest_count": len(data.nearest) if data else 0,
        },
    }
