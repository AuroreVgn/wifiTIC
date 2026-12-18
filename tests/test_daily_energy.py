"""Daily imported energy ("Énergie soutirée aujourd'hui")."""
from __future__ import annotations

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.sensor import SensorStateClass
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry, mock_restore_cache

from custom_components.wifitic.const import DOMAIN
from custom_components.wifitic.sensor import consumption_total

from .conftest import entity_id, publish, setup_entry, with_counters


@pytest.mark.parametrize(
    ("counters", "expected"),
    [
        ([{"value": 43414118}], 43414118),  # Base: a single index
        ([{"value": 10}, {"value": 20}], 30),  # HP/HC
        ([{"value": 1}, {"value": 2}, {"value": 3}, {"value": 4}], 10),  # Zen Flex
        ([], None),
        ([{"value": 10}, {"value": "invalid"}], None),
        ([{"value": 10}, {}], None),
        (None, None),
    ],
)
def test_consumption_total(counters, expected) -> None:
    """The total covers every index of the contract, whatever their number."""
    data = {"consumption": {"counters": counters}} if counters is not None else {}
    assert consumption_total(data) == expected


async def test_single_index_contract(
    hass: HomeAssistant, init_integration: MockConfigEntry, mqtt_teleinfo: dict
) -> None:
    """A Base contract (one index) gets a daily value; it used to stay unavailable."""
    daily = entity_id(hass, init_integration, "consumption_today")

    await publish(hass, with_counters(mqtt_teleinfo, 43414123))
    assert hass.states.get(daily).state == "0"

    await publish(hass, with_counters(mqtt_teleinfo, 43414623))
    state = hass.states.get(daily)
    assert state.state == "500"
    # Midnight reset must be a new cycle for statistics, not negative energy.
    assert state.attributes["state_class"] == SensorStateClass.TOTAL_INCREASING


async def test_index_count_change_starts_new_baseline(
    hass: HomeAssistant, init_integration: MockConfigEntry, mqtt_teleinfo: dict
) -> None:
    """A different set of indexes is not counted as consumption."""
    daily = entity_id(hass, init_integration, "consumption_today")

    await publish(hass, with_counters(mqtt_teleinfo, 1000))
    await publish(hass, with_counters(mqtt_teleinfo, 1100))
    assert hass.states.get(daily).state == "100"

    # Contract change: a second index appears, total jumps by 50 kWh.
    await publish(hass, with_counters(mqtt_teleinfo, 1100, 50000))
    assert hass.states.get(daily).state == "100"

    await publish(hass, with_counters(mqtt_teleinfo, 1150, 50000))
    assert hass.states.get(daily).state == "150"


@pytest.mark.freeze_time("2026-12-09T12:00:00+01:00")
async def test_restore_from_previous_day_ignores_old_baseline(
    hass: HomeAssistant, config_entry: MockConfigEntry, mqtt_teleinfo: dict
) -> None:
    """After a restart across midnight, the first reading is the new baseline."""
    await hass.config.async_set_time_zone("Europe/Paris")
    registry_entry = er.async_get(hass).async_get_or_create(
        "sensor",
        DOMAIN,
        f"{config_entry.entry_id}_consumption_today",
        suggested_object_id="wifitic_daily",
        config_entry=config_entry,
    )
    mock_restore_cache(
        hass,
        [
            State(
                registry_entry.entity_id,
                "1234",
                {"counter_baseline_wh": 1000, "counter_day": "2026-12-08"},
            )
        ],
    )
    await setup_entry(hass, config_entry)

    # 4000 Wh were used between yesterday's last reading and now: they
    # cannot be attributed to today.
    await publish(hass, with_counters(mqtt_teleinfo, 5000))
    assert hass.states.get(registry_entry.entity_id).state == "0"

    await publish(hass, with_counters(mqtt_teleinfo, 5200))
    assert hass.states.get(registry_entry.entity_id).state == "200"


@pytest.mark.freeze_time("2026-12-09T23:30:00+00:00")
async def test_day_follows_home_assistant_time_zone(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    mqtt_teleinfo: dict,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The day changes at local midnight, not at the process (UTC) midnight."""
    # 23:30 UTC is already 00:30 on 10 December in Paris.
    await hass.config.async_set_time_zone("Europe/Paris")
    await setup_entry(hass, config_entry)
    daily = entity_id(hass, config_entry, "consumption_today")

    await publish(hass, with_counters(mqtt_teleinfo, 1000))
    await publish(hass, with_counters(mqtt_teleinfo, 1100))
    assert hass.states.get(daily).state == "100"
    assert hass.states.get(daily).attributes["counter_day"] == "2026-12-10"

    # UTC midnight (01:05 in Paris): still the same local day.
    freezer.move_to("2026-12-10T00:05:00+00:00")
    await publish(hass, with_counters(mqtt_teleinfo, 1150))
    assert hass.states.get(daily).state == "150"
