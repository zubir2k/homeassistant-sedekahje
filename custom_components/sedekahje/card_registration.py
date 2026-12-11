"""Serve and register the bundled Sedekah Je Lovelace card."""
from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

CARD_FILENAME = "sedekahje-card.js"
CARD_URL_BASE = "/sedekahje"
CARD_URL = f"{CARD_URL_BASE}/{CARD_FILENAME}"
CACHE_HEADERS = True

_REGISTERED_KEY = f"{DOMAIN}_card_registered"
_LOVELACE_KEY = "lovelace"


def _lovelace_resources(hass: HomeAssistant) -> tuple[str | None, Any]:
    """Return (resource_mode, resource_collection), or (None, None) if unavailable."""
    data = hass.data.get(_LOVELACE_KEY)
    if data is None:
        return None, None
    if isinstance(data, dict):
        return data.get("mode"), data.get("resources")
    mode = getattr(data, "resource_mode", None)
    if mode is None:
        mode = getattr(data, "mode", None)
    return mode, getattr(data, "resources", None)


async def _async_ensure_loaded(resources: Any) -> bool:
    if getattr(resources, "loaded", True):
        return True
    try:
        await resources.async_get_info()
    except Exception:  # noqa: BLE001
        _LOGGER.debug("Could not load Lovelace resources", exc_info=True)
    return bool(getattr(resources, "loaded", False))


def _our_resources(resources: Any) -> list[dict[str, Any]]:
    return [
        item
        for item in (resources.async_items() or [])
        if str(item.get("url", "")).split("?", 1)[0] == CARD_URL
    ]


def _file_digest(path: Path) -> str | None:
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


async def async_register_card(hass: HomeAssistant) -> None:
    """Serve the frontend folder and register sedekahje-card.js in Lovelace."""
    if hass.data.get(_REGISTERED_KEY):
        return
    if not hasattr(hass, "http") or hass.http is None:
        return

    frontend_dir = Path(__file__).parent / "frontend"
    card_path = frontend_dir / CARD_FILENAME
    digest = await hass.async_add_executor_job(_file_digest, card_path)
    if digest is None:
        return

    try:
        from homeassistant.components.http import StaticPathConfig

        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL_BASE, str(frontend_dir), CACHE_HEADERS)]
        )
    except Exception:  # noqa: BLE001
        _LOGGER.debug("Could not register static path %s", CARD_URL_BASE, exc_info=True)
        return

    versioned_url = f"{CARD_URL}?v={digest}"
    mode, resources = _lovelace_resources(hass)

    if mode == "storage" and resources is not None and await _async_ensure_loaded(resources):
        existing = _our_resources(resources)
        if not existing:
            try:
                await resources.async_create_item(
                    {"res_type": "module", "url": versioned_url}
                )
            except Exception:  # noqa: BLE001
                _LOGGER.debug("Could not create Lovelace resource", exc_info=True)
        else:
            first = existing[0]
            if first.get("url") != versioned_url:
                try:
                    await resources.async_update_item(
                        first["id"], {"res_type": "module", "url": versioned_url}
                    )
                except Exception:  # noqa: BLE001
                    _LOGGER.debug("Could not update Lovelace resource", exc_info=True)
    else:
        try:
            from homeassistant.components.frontend import add_extra_js_url

            add_extra_js_url(hass, versioned_url)
        except Exception:  # noqa: BLE001
            _LOGGER.debug("Could not add extra JS URL", exc_info=True)

    hass.data[_REGISTERED_KEY] = True
