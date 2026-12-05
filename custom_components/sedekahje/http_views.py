"""HTTP API views for the Sedekah Je Lovelace card."""
from __future__ import annotations

from dataclasses import asdict
from typing import Any

from aiohttp import web
from sedekahje import SedekahJeClient, SedekahJeError, generate_qr_png

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN
from .coordinator import async_resolve_institution_slug
from .qr_frame import frame_qr_png

_VIEWS_REGISTERED_KEY = f"{DOMAIN}_views_registered"


def _institution_payload(inst: Any) -> dict[str, Any]:
    data = asdict(inst)
    data["url"] = inst.url
    return data


class SedekahJeNearbyView(HomeAssistantView):
    """Return nearest Sedekah.je institutions for given coordinates."""

    url = "/api/sedekahje/nearby"
    name = "api:sedekahje:nearby"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            lat = float(request.query.get("lat", hass.config.latitude or 0))
            lon = float(request.query.get("lon", hass.config.longitude or 0))
            limit = min(20, max(1, int(request.query.get("limit", "8"))))
        except ValueError:
            return self.json_message("Invalid coordinates or limit", status_code=400)

        state = request.query.get("state", "")
        category = request.query.get("category", "")
        client = SedekahJeClient(async_get_clientsession(hass))
        try:
            items = await client.get_nearest(
                lat, lon, limit=limit, state=state, category=category
            )
        except SedekahJeError as err:
            return self.json_message(str(err), status_code=502)

        return self.json({"institutions": [_institution_payload(i) for i in items]})


class SedekahJeRandomView(HomeAssistantView):
    """Return a random Sedekah.je institution."""

    url = "/api/sedekahje/random"
    name = "api:sedekahje:random"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        state = request.query.get("state", "")
        category = request.query.get("category", "")
        client = SedekahJeClient(async_get_clientsession(hass))
        try:
            inst = await client.get_random(state=state, category=category)
            await async_resolve_institution_slug(client, inst)
        except SedekahJeError as err:
            return self.json_message(str(err), status_code=502)

        return self.json({"institution": _institution_payload(inst)})


class SedekahJeQrView(HomeAssistantView):
    """Render QR PNG bytes for any Sedekah.je qrContent payload."""

    url = "/api/sedekahje/qr"
    name = "api:sedekahje:qr"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        content = request.query.get("content", "")
        if not content:
            return self.json_message("Missing qr content", status_code=400)
        try:
            raw_png = generate_qr_png(content, scale=8, border=2)
        except ValueError as err:
            return self.json_message(str(err), status_code=400)

        framed = request.query.get("framed", "0") == "1"
        if framed:
            payments = [p for p in request.query.get("payment", "").split(",") if p]
            inst_name = request.query.get("name", "")
            png_bytes = await hass.async_add_executor_job(
                frame_qr_png, raw_png, payments, inst_name
            )
        else:
            png_bytes = raw_png

        return web.Response(
            body=png_bytes,
            content_type="image/png",
            headers={"Cache-Control": "public, max-age=86400"},
        )


class SedekahJeJumaatQrView(HomeAssistantView):
    """Serve the current featured/Jumaat QR PNG for persistent notifications."""

    url = "/api/sedekahje/jumaat_qr.png"
    name = "api:sedekahje:jumaat_qr"
    requires_auth = False

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            coordinator = getattr(entry, "runtime_data", None)
            data = getattr(coordinator, "data", None)
            if data and data.qr_png:
                return web.Response(
                    body=data.qr_png,
                    content_type="image/png",
                    headers={"Cache-Control": "no-cache, max-age=0"},
                )
        return self.json_message("QR image not available", status_code=404)


def async_register_views(hass: HomeAssistant) -> None:
    """Register Sedekah Je HTTP views once."""
    if hass.data.get(_VIEWS_REGISTERED_KEY):
        return
    if not hasattr(hass, "http") or hass.http is None:
        return

    hass.http.register_view(SedekahJeNearbyView)
    hass.http.register_view(SedekahJeRandomView)
    hass.http.register_view(SedekahJeQrView)
    hass.http.register_view(SedekahJeJumaatQrView)
    hass.data[_VIEWS_REGISTERED_KEY] = True
