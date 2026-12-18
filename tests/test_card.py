"""Registration of the bundled card as a Lovelace resource."""

from __future__ import annotations

import pytest
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry

from custom_components.wifitic.card import CARD_URL, _card_version

from .conftest import setup_entry


@pytest.fixture
async def resources(hass: HomeAssistant):
    assert await async_setup_component(hass, "lovelace", {})
    collection = hass.data[LOVELACE_DATA].resources
    await collection.async_load()
    return collection


def card_urls(resources) -> list[str]:
    return [item["url"] for item in resources.async_items() if item["url"].startswith(CARD_URL)]


async def test_resource_is_versioned(hass: HomeAssistant, resources, config_entry: MockConfigEntry) -> None:
    await setup_entry(hass, config_entry)
    assert card_urls(resources) == [f"{CARD_URL}?v={_card_version()}"]


@pytest.mark.parametrize("old_url", [CARD_URL, f"{CARD_URL}?v=0123456789"])
async def test_existing_resource_is_updated(
    hass: HomeAssistant, resources, config_entry: MockConfigEntry, old_url: str
) -> None:
    """An older card URL is replaced, so the new card is fetched after an update."""
    await resources.async_create_item({"res_type": "module", "url": old_url})
    await setup_entry(hass, config_entry)
    assert card_urls(resources) == [f"{CARD_URL}?v={_card_version()}"]


async def test_other_resources_untouched(hass: HomeAssistant, resources, config_entry: MockConfigEntry) -> None:
    await resources.async_create_item({"res_type": "module", "url": "/local/other-card.js"})
    await setup_entry(hass, config_entry)
    assert "/local/other-card.js" in [item["url"] for item in resources.async_items()]
