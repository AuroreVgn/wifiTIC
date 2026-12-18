"""Diagnostics download: useful payloads, no secrets."""

from __future__ import annotations

import json

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.diagnostics import get_diagnostics_for_config_entry

from custom_components.wifitic.const import DATA_COORDINATOR, DOMAIN

from .conftest import publish

REDACTED = "**REDACTED**"


async def test_diagnostics(
    hass: HomeAssistant, hass_client, config_entry: MockConfigEntry, mqtt_teleinfo: dict
) -> None:
    hass.config_entries.async_update_entry(
        config_entry, data={**config_entry.data, "username": "admin", "password": "rest-secret"}
    )
    assert await async_setup_component(hass, "diagnostics", {})
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    await publish(hass, mqtt_teleinfo)
    coordinator = hass.data[DOMAIN][config_entry.entry_id][DATA_COORDINATOR]
    coordinator.data["mqtt"] = {
        "active": True, "uri": "mqtt://mqtt_user:mqtt-secret@broker.lan", "user": "mqtt_user", "password": "mqtt-secret",
    }
    coordinator.data["config"] = {"hostname": "wifitic_abcdef", "IP": "192.168.1.20", "mac": "aa:bb:cc:dd:ee:ff", "Version": "1.4.1"}

    result = await get_diagnostics_for_config_entry(hass, hass_client, config_entry)

    text = json.dumps(result)
    for secret in ("rest-secret", "mqtt-secret", "mqtt_user", "192.168.1.20", "aa:bb:cc:dd:ee:ff", "wifitic_abcdef", "wifitic.test"):
        assert secret not in text, secret
    assert result["entry"]["data"]["password"] == REDACTED
    assert result["rest"]["data"]["mqtt"]["password"] == REDACTED
    # The meter number (PRM) is masked; what helps debugging is kept.
    assert result["mqtt"]["teleinfo"]["counter"]["id"] == REDACTED
    assert result["mqtt"]["teleinfo"]["counter"]["type"] == mqtt_teleinfo["counter"]["type"]
    assert result["rest"]["data"]["config"]["Version"] == "1.4.1"
    assert result["rest"]["data"]["periods"]["name"] == "Base"
    assert result["mqtt"]["online"] is not False
