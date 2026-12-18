"""Diagnostics: what the integration receives, with secrets masked."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DATA_COORDINATOR, DATA_MQTT, DOMAIN

# Credentials (REST, and the MQTT broker's from /rest/configuration/MQTT,
# whose URI may embed them), network identifiers of the home, and the
# meter's number (PRM), which identifies the delivery point.
TO_REDACT = {
    "password",
    "username",
    "user",
    "uri",
    "host",
    "hostname",
    "IP",
    "Gateway",
    "dns1",
    "dns2",
    "mac",
    "id",
}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    store = hass.data[DOMAIN][entry.entry_id]
    coordinator = store[DATA_COORDINATOR]
    mqtt = store[DATA_MQTT]
    return async_redact_data(
        {
            "entry": {"data": dict(entry.data), "options": dict(entry.options)},
            "rest": {
                "last_update_success": coordinator.last_update_success,
                "data": coordinator.data,
            },
            "mqtt": {"online": mqtt.online, "teleinfo": mqtt.data},
        },
        TO_REDACT,
    )
