from __future__ import annotations
from typing import Any
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_USERNAME, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType
from .api import WiFiTICApi, WiFiTICApiError, WiFiTICAuthError
from .const import DOMAIN, CONF_MQTT_TOPIC, DEFAULT_MQTT_TOPIC


def _schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema({
        vol.Required(CONF_HOST, default=defaults.get(CONF_HOST, vol.UNDEFINED)): str,
        vol.Optional(CONF_USERNAME, default=defaults.get(CONF_USERNAME, "")): str,
        vol.Optional(CONF_PASSWORD, default=defaults.get(CONF_PASSWORD, "")): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        ),
        vol.Required(CONF_MQTT_TOPIC, default=defaults.get(CONF_MQTT_TOPIC, DEFAULT_MQTT_TOPIC)): str,
    })


class WiFiTICConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _meter_id(self, user_input: dict[str, Any], errors: dict[str, str]) -> str | None:
        """Unique ID of the meter behind these settings, or None with errors set."""
        api = WiFiTICApi(async_get_clientsession(self.hass), user_input[CONF_HOST], user_input.get(CONF_USERNAME), user_input.get(CONF_PASSWORD))
        try:
            info = await api.teleinfo()
        except WiFiTICAuthError:
            errors["base"] = "invalid_auth"
        except WiFiTICApiError:
            errors["base"] = "cannot_connect"
        else:
            return f"wifitic_{info.get('counter', {}).get('id') or user_input[CONF_HOST]}"
        return None

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input and (meter := await self._meter_id(user_input, errors)):
            await self.async_set_unique_id(meter)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title="WiFiTIC", data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema(user_input or {}), errors=errors)

    async def async_step_reconfigure(self, user_input=None):
        """Change the address, credentials or MQTT topic of the same meter."""
        entry = self._get_reconfigure_entry()
        errors = {}
        if user_input and (meter := await self._meter_id(user_input, errors)):
            await self.async_set_unique_id(meter)
            # Another meter would mix two meters' history under one device.
            self._abort_if_unique_id_mismatch(reason="wrong_device")
            return self.async_update_reload_and_abort(entry, data_updates=user_input)
        return self.async_show_form(
            step_id="reconfigure", data_schema=_schema(user_input or dict(entry.data)), errors=errors
        )
