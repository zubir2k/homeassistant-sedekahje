"""Tests for Sedekah Je diagnostics."""
from __future__ import annotations

from unittest.mock import MagicMock

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.sedekahje.const import (
    CONF_CATEGORY,
    CONF_JUMAAT_REMINDER,
    CONF_JUMAAT_TIME,
    CONF_STATE,
    DOMAIN,
)
from custom_components.sedekahje.diagnostics import (
    async_get_config_entry_diagnostics,
)


async def test_diagnostics_returns_coordinator_summary(
    hass: HomeAssistant, mock_sedekahje_client: MagicMock
) -> None:
    """Test diagnostics includes coordinator statistics and featured institution."""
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

    diag = await async_get_config_entry_diagnostics(hass, entry)

    assert diag["entry"]["data"][CONF_STATE] == "Selangor"
    assert diag["coordinator"]["total_count"] == 2412
    assert diag["coordinator"]["featured_institution"]["name"] == "Masjid Jamiatul Islamiah"
    assert diag["coordinator"]["has_qr_png"] is True
    assert diag["coordinator"]["nearest_count"] == 1
