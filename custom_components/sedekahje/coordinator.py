"""DataUpdateCoordinator for Sedekah Je."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from typing import Any

from sedekahje import Institution, SedekahJeClient, SedekahJeError

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CATEGORY,
    CONF_ENTITY_ID,
    CONF_STATE,
    DEFAULT_ENTITY_ID,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    JUMAAT_NOTIFICATION_ID,
)
from .qr_frame import frame_qr_png

_LOGGER = logging.getLogger(__name__)


async def async_resolve_institution_slug(
    client: SedekahJeClient, institution: Institution
) -> Institution:
    """Resolve missing slug on /api/random results via /api/institutions."""
    if institution.slug:
        return institution
    try:
        page = await client.get_institutions(
            search=institution.name,
            state=institution.state,
            category=institution.category,
            limit=5,
        )
        for candidate in page.institutions:
            if candidate.id == institution.id and candidate.slug:
                institution.slug = candidate.slug
                break
    except SedekahJeError:
        pass
    return institution


@dataclass(slots=True)
class SedekahJeData:
    """Snapshot of Sedekah Je data held by the coordinator."""

    institution: Institution
    qr_png: bytes | None
    total_count: int
    category_counts: dict[str, int]
    nearest: list[Institution]
    nearest_qr_png: bytes | None
    last_updated: datetime


class SedekahJeDataUpdateCoordinator(DataUpdateCoordinator[SedekahJeData]):
    """Coordinate Sedekah.je API polling, QR generation, and Jumaat reminders."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.config_entry = entry
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=DEFAULT_UPDATE_INTERVAL,
        )
        self.client = SedekahJeClient(async_get_clientsession(hass))

    @property
    def configured_state(self) -> str:
        """Return the configured state filter (empty string for all)."""
        return str(
            self.config_entry.options.get(
                CONF_STATE, self.config_entry.data.get(CONF_STATE, "")
            )
            or ""
        )

    @property
    def configured_category(self) -> str:
        """Return the configured category filter (empty string for all)."""
        return str(
            self.config_entry.options.get(
                CONF_CATEGORY, self.config_entry.data.get(CONF_CATEGORY, "")
            )
            or ""
        )

    @property
    def configured_entity_id(self) -> str:
        """Return the tracked person/zone entity ID."""
        return str(
            self.config_entry.options.get(
                CONF_ENTITY_ID,
                self.config_entry.data.get(CONF_ENTITY_ID, DEFAULT_ENTITY_ID),
            )
            or DEFAULT_ENTITY_ID
        )

    def _resolve_coordinates(self) -> tuple[float | None, float | None]:
        """Resolve (lat, lon) from tracked person/zone entity or Home config."""
        state_obj = self.hass.states.get(self.configured_entity_id)
        if state_obj is not None:
            lat = state_obj.attributes.get("latitude")
            lon = state_obj.attributes.get("longitude")
            if lat is not None and lon is not None:
                return float(lat), float(lon)
        return self.hass.config.latitude, self.hass.config.longitude

    async def _fetch_bundle(
        self,
        *,
        state: str | None = None,
        category: str | None = None,
    ) -> SedekahJeData:
        eff_state = self.configured_state if state is None else state
        eff_category = self.configured_category if category is None else category

        institution = await self.client.get_random(
            state=eff_state, category=eff_category
        )
        await async_resolve_institution_slug(self.client, institution)

        raw_qr_png = await self.client.get_qr_png(institution)
        qr_png = (
            await self.hass.async_add_executor_job(
                frame_qr_png,
                raw_qr_png,
                institution.supported_payment,
                institution.name,
            )
            if raw_qr_png
            else None
        )
        total_count, category_counts = await self.client.get_category_counts()

        nearest: list[Institution] = []
        nearest_qr_png: bytes | None = None
        lat, lon = self._resolve_coordinates()
        if lat is not None and lon is not None:
            nearest = await self.client.get_nearest(
                lat, lon, limit=5, state=eff_state, category=eff_category
            )
            if nearest:
                raw_nearest_png = await self.client.get_qr_png(nearest[0])
                if raw_nearest_png:
                    nearest_qr_png = await self.hass.async_add_executor_job(
                        frame_qr_png,
                        raw_nearest_png,
                        nearest[0].supported_payment,
                        nearest[0].name,
                    )

        return SedekahJeData(
            institution=institution,
            qr_png=qr_png,
            total_count=total_count,
            category_counts=category_counts,
            nearest=nearest,
            nearest_qr_png=nearest_qr_png,
            last_updated=dt_util.utcnow(),
        )

    async def _async_update_data(self) -> SedekahJeData:
        """Fetch latest random institution, QR PNG, counts, and nearest list."""
        try:
            return await self._fetch_bundle()
        except SedekahJeError as err:
            raise UpdateFailed(f"Error communicating with Sedekah.je: {err}") from err

    async def async_refresh_random(
        self,
        *,
        state: str | None = None,
        category: str | None = None,
    ) -> Institution:
        """Pick a new random institution and push an immediate coordinator update."""
        try:
            bundle = await self._fetch_bundle(state=state, category=category)
        except SedekahJeError as err:
            raise UpdateFailed(f"Failed to fetch random institution: {err}") from err
        self.async_set_updated_data(bundle)
        return bundle.institution

    def _resolve_qr_image_url(self, inst: Institution) -> str | None:
        """Resolve a persistent-notification-safe URL for the featured QR PNG."""
        if self.data and self.data.qr_png:
            ts = int(self.data.last_updated.timestamp())
            return f"/api/sedekahje/jumaat_qr.png?v={ts}"
        return inst.qr_image

    async def async_send_jumaat_notification(
        self,
        *,
        state: str | None = None,
        category: str | None = None,
        refresh: bool = True,
    ) -> None:
        """Send a persistent notification with a random QR for Sedekah Jumaat."""
        if refresh or self.data is None:
            await self.async_refresh_random(state=state, category=category)

        assert self.data is not None
        inst = self.data.institution
        payments = ", ".join(p.upper() for p in inst.supported_payment) or "DuitNow QR"
        location_parts = [part for part in (inst.city, inst.state) if part]
        location_str = ", ".join(location_parts) or "Malaysia"

        lines = [
            "Jom berinfak sempena hari Jumaat! Scan kod QR di bawah untuk menyumbang secara terus:",
            "",
            f"**{inst.name}**",
            f"- **Kategori:** {inst.category.title()}",
            f"- **Lokasi:** {location_str}",
            f"- **Pembayaran:** {payments}",
        ]

        qr_url = self._resolve_qr_image_url(inst)
        if qr_url:
            lines.extend(["", f"![Sedekah Jumaat QR]({qr_url})"])

        lines.extend(["", f"[Buka di Sedekah.je]({inst.url})"])

        service_data: dict[str, Any] = {
            "notification_id": JUMAAT_NOTIFICATION_ID,
            "title": f"Sedekah Jumaat — {inst.name}",
            "message": "\n".join(lines),
        }
        await self.hass.services.async_call(
            "persistent_notification",
            "create",
            service_data,
            blocking=True,
        )
