"""Tests for Sedekah Je config flow."""
from __future__ import annotations

from unittest.mock import MagicMock

from sedekahje import SedekahJeConnectionError

from custom_components.sedekahje.const import (
    CONF_CATEGORY,
    CONF_JUMAAT_REMINDER,
    CONF_JUMAAT_TIME,
    CONF_STATE,
    DOMAIN,
)
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType


async def test_user_flow_success(
    hass: HomeAssistant, mock_sedekahje_client: MagicMock
) -> None:
    """Test successful config flow creation."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM

    result2 = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_STATE: "Selangor",
            CONF_CATEGORY: "masjid",
            CONF_JUMAAT_REMINDER: True,
            CONF_JUMAAT_TIME: "12:00:00",
        },
    )
    assert result2["type"] is FlowResultType.CREATE_ENTRY
    assert result2["title"] == "Sedekah Je"
    assert result2["data"][CONF_STATE] == "Selangor"
    assert result2["data"][CONF_JUMAAT_REMINDER] is True


async def test_user_flow_cannot_connect(
    hass: HomeAssistant, mock_sedekahje_client: MagicMock
) -> None:
    """Test error handling when API is unreachable."""
    mock_sedekahje_client.get_random.side_effect = SedekahJeConnectionError("timeout")

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result2 = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_STATE: "",
            CONF_CATEGORY: "",
            CONF_JUMAAT_REMINDER: True,
            CONF_JUMAAT_TIME: "12:00:00",
        },
    )
    assert result2["type"] is FlowResultType.FORM
    assert result2["errors"] == {"base": "cannot_connect"}
