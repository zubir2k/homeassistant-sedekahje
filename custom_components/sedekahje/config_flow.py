"""Config flow for Sedekah Je integration."""
from __future__ import annotations

from typing import Any

from sedekahje import CATEGORIES, STATES, SedekahJeClient, SedekahJeError
import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TimeSelector,
)

from .const import (
    CONF_CATEGORY,
    CONF_ENTITY_ID,
    CONF_JUMAAT_REMINDER,
    CONF_JUMAAT_TIME,
    CONF_SCAN_INTERVAL,
    CONF_STATE,
    DEFAULT_ENTITY_ID,
    DEFAULT_JUMAAT_REMINDER,
    DEFAULT_JUMAAT_TIME,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DOMAIN,
)


def _state_selector() -> SelectSelector:
    options = [SelectOptionDict(value="", label="All States")] + [
        SelectOptionDict(value=s, label=s) for s in STATES
    ]
    return SelectSelector(
        SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN)
    )


def _category_selector() -> SelectSelector:
    options = [SelectOptionDict(value="", label="All Categories")] + [
        SelectOptionDict(value=c, label=c.title()) for c in CATEGORIES
    ]
    return SelectSelector(
        SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN)
    )


def _build_schema(defaults: dict[str, Any], include_interval: bool = False) -> vol.Schema:
    fields: dict[Any, Any] = {
        vol.Optional(
            CONF_ENTITY_ID, default=defaults.get(CONF_ENTITY_ID, DEFAULT_ENTITY_ID)
        ): EntitySelector(EntitySelectorConfig(domain=["person", "zone"])),
        vol.Optional(
            CONF_STATE, default=defaults.get(CONF_STATE, "")
        ): _state_selector(),
        vol.Optional(
            CONF_CATEGORY, default=defaults.get(CONF_CATEGORY, "")
        ): _category_selector(),
        vol.Optional(
            CONF_JUMAAT_REMINDER,
            default=defaults.get(CONF_JUMAAT_REMINDER, DEFAULT_JUMAAT_REMINDER),
        ): BooleanSelector(),
        vol.Optional(
            CONF_JUMAAT_TIME,
            default=defaults.get(CONF_JUMAAT_TIME, DEFAULT_JUMAAT_TIME),
        ): TimeSelector(),
    }
    if include_interval:
        fields[
            vol.Optional(
                CONF_SCAN_INTERVAL,
                default=defaults.get(
                    CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_HOURS
                ),
            )
        ] = NumberSelector(
            NumberSelectorConfig(
                min=1, max=168, step=1, mode=NumberSelectorMode.BOX
            )
        )
    return vol.Schema(fields)


class SedekahJeConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Sedekah Je."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return SedekahJeOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial setup step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            client = SedekahJeClient(async_get_clientsession(self.hass))
            try:
                await client.get_random(
                    state=user_input.get(CONF_STATE, ""),
                    category=user_input.get(CONF_CATEGORY, ""),
                )
            except SedekahJeError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(DOMAIN)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="Sedekah Je",
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user",
            data_schema=_build_schema(user_input or {}),
            errors=errors,
        )


class SedekahJeOptionsFlow(OptionsFlow):
    """Handle options for Sedekah Je."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the integration options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=_build_schema(current, include_interval=True),
        )
