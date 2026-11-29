"""Fixtures for Sedekah Je tests."""
from __future__ import annotations

from collections.abc import Generator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sedekahje import Institution

SAMPLE_INSTITUTION = Institution(
    id=2688,
    name="Masjid Jamiatul Islamiah",
    slug="masjid-jamiatul-islamiah",
    category="masjid",
    state="Selangor",
    city="Teluk Panglima Garang",
    qr_image="https://example.com/qr.jpg",
    qr_content="00020201021126420014A000000615000101066033460210MD00140522",
    supported_payment=["duitnow"],
    latitude=2.9302265,
    longitude=101.4726872,
    distance_km=1.4,
)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations in Home Assistant test harness."""


@pytest.fixture
def mock_sedekahje_client() -> Generator[MagicMock]:
    """Mock SedekahJeClient across config_flow and coordinator."""
    client = MagicMock()
    client.get_random = AsyncMock(return_value=SAMPLE_INSTITUTION)
    client.get_qr_png = AsyncMock(return_value=b"\x89PNG\r\n\x1a\nfake")
    client.get_category_counts = AsyncMock(
        return_value=(2412, {"masjid": 1412, "surau": 673, "tahfiz": 109})
    )
    client.get_nearest = AsyncMock(return_value=[SAMPLE_INSTITUTION])

    with (
        patch(
            "custom_components.sedekahje.config_flow.SedekahJeClient",
            return_value=client,
        ),
        patch(
            "custom_components.sedekahje.coordinator.SedekahJeClient",
            return_value=client,
        ),
    ):
        yield client
