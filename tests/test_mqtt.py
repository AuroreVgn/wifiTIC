"""MQTT payload handling."""
from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry

from custom_components.wifitic.const import DATA_MQTT, DOMAIN

from .conftest import entity_id, publish


async def test_live_payload_is_read(
    hass: HomeAssistant, init_integration: MockConfigEntry, mqtt_teleinfo: dict
) -> None:
    """A real captured payload reaches the entities."""
    await publish(hass, mqtt_teleinfo)
    assert hass.states.get(entity_id(hass, init_integration, "tic_state")).state == "ok"
    assert hass.states.get(entity_id(hass, init_integration, "tariff_period")).state == "Toutes heures"


@pytest.mark.parametrize("payload", ["42", "[]", "null", '"text"', "not json"])
async def test_non_object_payload_is_ignored(
    hass: HomeAssistant, init_integration: MockConfigEntry, mqtt_teleinfo: dict, payload: str
) -> None:
    """Anything but a JSON object keeps the last valid data."""
    await publish(hass, mqtt_teleinfo)
    await publish(hass, payload)

    mqtt = hass.data[DOMAIN][init_integration.entry_id][DATA_MQTT]
    assert mqtt.data == mqtt_teleinfo
    assert hass.states.get(entity_id(hass, init_integration, "tic_state")).state == "ok"
