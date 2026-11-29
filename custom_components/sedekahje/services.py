"""Service actions for Sedekah Je."""
from __future__ import annotations

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall

from .const import DOMAIN, SERVICE_NEXT_RANDOM, SERVICE_SEND_JUMAAT_REMINDER

SERVICE_NEXT_RANDOM_SCHEMA = vol.Schema(
    {
        vol.Optional("state", default=""): str,
        vol.Optional("category", default=""): str,
    }
)

SERVICE_SEND_JUMAAT_SCHEMA = vol.Schema(
    {
        vol.Optional("state", default=""): str,
        vol.Optional("category", default=""): str,
        vol.Optional("refresh", default=True): bool,
    }
)


def _get_coordinators(hass: HomeAssistant) -> list:
    return [
        entry.runtime_data
        for entry in hass.config_entries.async_loaded_entries(DOMAIN)
        if hasattr(entry, "runtime_data") and entry.runtime_data is not None
    ]


def async_register_services(hass: HomeAssistant) -> None:
    """Register Sedekah Je services if not already registered."""

    async def _handle_next_random(call: ServiceCall) -> None:
        state = call.data.get("state") or None
        category = call.data.get("category") or None
        for coordinator in _get_coordinators(hass):
            await coordinator.async_refresh_random(
                state=state, category=category
            )

    async def _handle_send_jumaat(call: ServiceCall) -> None:
        state = call.data.get("state") or None
        category = call.data.get("category") or None
        refresh = bool(call.data.get("refresh", True))
        for coordinator in _get_coordinators(hass):
            await coordinator.async_send_jumaat_notification(
                state=state, category=category, refresh=refresh
            )

    if not hass.services.has_service(DOMAIN, SERVICE_NEXT_RANDOM):
        hass.services.async_register(
            DOMAIN,
            SERVICE_NEXT_RANDOM,
            _handle_next_random,
            schema=SERVICE_NEXT_RANDOM_SCHEMA,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_SEND_JUMAAT_REMINDER):
        hass.services.async_register(
            DOMAIN,
            SERVICE_SEND_JUMAAT_REMINDER,
            _handle_send_jumaat,
            schema=SERVICE_SEND_JUMAAT_SCHEMA,
        )


def async_unregister_services(hass: HomeAssistant) -> None:
    """Unregister Sedekah Je services."""
    if hass.services.has_service(DOMAIN, SERVICE_NEXT_RANDOM):
        hass.services.async_remove(DOMAIN, SERVICE_NEXT_RANDOM)
    if hass.services.has_service(DOMAIN, SERVICE_SEND_JUMAAT_REMINDER):
        hass.services.async_remove(DOMAIN, SERVICE_SEND_JUMAAT_REMINDER)
