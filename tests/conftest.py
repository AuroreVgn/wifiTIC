"""Shared fixtures: a WiFiTIC entry backed by mocked REST and MQTT."""
from __future__ import annotations

from collections.abc import AsyncGenerator
import copy
import json
from unittest.mock import Mock

import pytest

# pytest-homeassistant still patches this legacy Bluetooth helper in its
# mock_bluetooth_adapters fixture, although current habluetooth no longer
# exposes it. WiFiTIC does not use Bluetooth; keep the HA fixture operational.
import habluetooth.util as habluetooth_util

if not hasattr(habluetooth_util, "recover_adapter"):
    def _recover_adapter_compat(*args, **kwargs) -> None:
        """Compatibility placeholder for pytest-homeassistant's legacy patch."""

    habluetooth_util.recover_adapter = _recover_adapter_compat
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_mqtt_message,
    load_json_object_fixture,
)

from custom_components.wifitic.const import DOMAIN

HOST = "wifitic.test"
TOPIC = "/wifitic"


@pytest.fixture(autouse=True)
def auto_recorder(recorder_mock) -> None:
    """The integration depends on recorder, which must be mocked before hass."""


@pytest.fixture
def rest_teleinfo() -> dict:
    """REST /rest/teleinfo payload captured on a three-phase standard-mode meter."""
    return load_json_object_fixture("rest_teleinfo_tri_standard.json")


@pytest.fixture
def mqtt_teleinfo() -> dict:
    """MQTT <topic>/teleinfo payload captured on the same meter."""
    return load_json_object_fixture("mqtt_teleinfo_tri_standard.json")


@pytest.fixture
def rest_periods() -> dict:
    """Tariff periods of a Base contract, as /rest/teleinfo/periods returns them."""
    return {"name": "Base", "periods": ["Toutes heures"]}


@pytest.fixture
def mock_rest(aioclient_mock, rest_teleinfo, rest_periods):
    """Answer every REST endpoint the coordinator polls."""
    base = f"http://{HOST}"
    aioclient_mock.get(f"{base}/rest/teleinfo", json=rest_teleinfo)
    aioclient_mock.get(f"{base}/rest/teleinfo/jour", json={"jour": 0})
    aioclient_mock.get(f"{base}/rest/teleinfo/periods", json=rest_periods)
    aioclient_mock.get(f"{base}/rest/debug/teleinfo", json={"crcOk": 1, "crcError": 0})
    aioclient_mock.get(f"{base}/rest/configuration", json={"Version": "test"})
    aioclient_mock.get(f"{base}/rest/configuration/MQTT", json={"active": True})
    return aioclient_mock


@pytest.fixture
async def config_entry(
    hass: HomeAssistant, mqtt_mock, mqtt_client_mock, mock_rest
) -> AsyncGenerator[MockConfigEntry]:
    """A WiFiTIC config entry added to hass but not set up yet."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"host": HOST, "username": "", "password": "", "mqtt_topic": TOPIC},
        unique_id="wifitic_000000000000",
    )
    entry.add_to_hass(hass)
    yield entry
    # The mocked paho client opens a fake socket but never closes it; closing
    # it is what cancels HA's 1 s MQTT keep-alive timer on a real disconnect.
    mqtt_client_mock.on_socket_close(mqtt_client_mock, None, Mock(fileno=Mock(return_value=-1)))
    # Unload WiFiTIC, then MQTT, so no polling timer outlives the test.
    for loaded in (entry, *hass.config_entries.async_entries("mqtt")):
        if loaded.state is ConfigEntryState.LOADED:
            assert await hass.config_entries.async_unload(loaded.entry_id)
    await hass.async_block_till_done()


async def setup_entry(hass: HomeAssistant, entry: MockConfigEntry) -> MockConfigEntry:
    """Set up an entry and wait for its platforms."""
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.fixture
async def init_integration(hass: HomeAssistant, config_entry: MockConfigEntry) -> MockConfigEntry:
    """Set up one WiFiTIC config entry and return it."""
    return await setup_entry(hass, config_entry)


def entity_id(hass: HomeAssistant, entry: MockConfigEntry, key: str, domain: str = "sensor") -> str:
    """Entity ID from the stable unique ID, whatever the display name."""
    found = er.async_get(hass).async_get_entity_id(domain, DOMAIN, f"{entry.entry_id}_{key}")
    assert found is not None, f"no {domain} entity with key {key}"
    return found


async def publish(hass: HomeAssistant, payload: dict | str) -> None:
    """Deliver one teleinfo message as the module would publish it."""
    body = payload if isinstance(payload, str) else json.dumps(payload)
    async_fire_mqtt_message(hass, f"{TOPIC}/teleinfo", body)
    await hass.async_block_till_done()


def with_counters(payload: dict, *values: int) -> dict:
    """Copy of a teleinfo payload with the given tariff index values, in Wh."""
    result = copy.deepcopy(payload)
    result["consumption"]["counters"] = [{"value": value} for value in values]
    return result
