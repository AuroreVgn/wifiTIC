"""Tariff index sensors expose their number for the Lovelace card."""
from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry

from .conftest import entity_id, publish, with_counters

ZEN_FLEX = {
    "name": "Zen Flex",
    "periods": [
        "Heures creuses jour normal",
        "Heures pleines jour normal",
        "Heures creuses sobriété",
        "Heures pleines sobriété",
    ],
}


@pytest.mark.parametrize("rest_periods", [ZEN_FLEX])
async def test_index_sensors_expose_their_number(
    hass: HomeAssistant, init_integration: MockConfigEntry, mqtt_teleinfo: dict, rest_periods
) -> None:
    """Each index sensor carries tariff_index, whatever its name."""
    await publish(hass, with_counters(mqtt_teleinfo, 100, 200, 300, 400))
    for number in (1, 2, 3, 4):
        state = hass.states.get(entity_id(hass, init_integration, f"index_{number}"))
        assert state is not None
        assert state.attributes["tariff_index"] == number
