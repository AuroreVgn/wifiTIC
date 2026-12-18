"""Config flow: initial setup and reconfiguration."""

from __future__ import annotations

import copy
from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.common import MockConfigEntry

from custom_components.wifitic.const import DOMAIN

from .conftest import HOST, TOPIC

NEW_HOST = "wifitic-new.test"
SETTINGS = {"host": NEW_HOST, "username": "admin", "password": "secret", "mqtt_topic": "/maison/wifitic"}


async def test_user_step_creates_entry(hass: HomeAssistant, mock_rest) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    with patch("custom_components.wifitic.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"host": HOST, "username": "", "password": "", "mqtt_topic": TOPIC}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id == "wifitic_000000000000"


async def test_reconfigure_updates_and_reloads(
    hass: HomeAssistant, init_integration: MockConfigEntry, mock_rest, rest_teleinfo: dict
) -> None:
    """Same meter at a new address, with credentials and another topic."""
    mock_rest.get(f"http://{NEW_HOST}/rest/teleinfo", json=rest_teleinfo)
    result = await init_integration.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], SETTINGS)
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert dict(init_integration.data) == SETTINGS


async def test_reconfigure_refuses_another_meter(
    hass: HomeAssistant, init_integration: MockConfigEntry, mock_rest, rest_teleinfo: dict
) -> None:
    other = copy.deepcopy(rest_teleinfo)
    other["counter"]["id"] = "999999999999"
    mock_rest.get(f"http://{NEW_HOST}/rest/teleinfo", json=other)
    result = await init_integration.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], SETTINGS)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "wrong_device"
    assert init_integration.data["host"] == HOST


async def test_reconfigure_cannot_connect(
    hass: HomeAssistant, init_integration: MockConfigEntry, mock_rest
) -> None:
    """An unreachable address keeps the form open, with the entered values."""
    mock_rest.get(f"http://{NEW_HOST}/rest/teleinfo", status=500)
    result = await init_integration.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], SETTINGS)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
    assert init_integration.data["host"] == HOST
