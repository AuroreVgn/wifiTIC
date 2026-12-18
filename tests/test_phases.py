"""Single- and three-phase meters: combined values and per-phase entities."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.wifitic.const import DOMAIN
from custom_components.wifitic.phases import (
    is_three_phase,
    max_current,
    mean_voltage,
    phase_imbalance,
    phase_values,
    phase_usages,
    subscribed_power_detail,
    subscription_usage_detail,
    total_apparent_power,
)

from .conftest import entity_id, publish

FIXTURES = Path(__file__).parent / "fixtures"


def payload(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


TRI_STANDARD = payload("mqtt_teleinfo_tri_standard.json")  # captured
TRI_HISTORIC = payload("teleinfo_tri_historic_synthetic.json")
MONO_STANDARD = payload("teleinfo_mono_standard_synthetic.json")


# ------------------------------------------------------------------ helpers


def test_helpers_on_three_phase_standard() -> None:
    assert is_three_phase(TRI_STANDARD)
    assert phase_values(TRI_STANDARD, "app") == [404, 561, 586]
    assert total_apparent_power(TRI_STANDARD) == 1551
    assert max_current(TRI_STANDARD) == 3
    assert mean_voltage(TRI_STANDARD) == 229.3  # (232 + 227 + 229) / 3


def test_helpers_on_three_phase_historic() -> None:
    """Historic mode: no per-phase power and no voltage, total in papp_g."""
    assert is_three_phase(TRI_HISTORIC)
    assert phase_values(TRI_HISTORIC, "app") is None
    assert total_apparent_power(TRI_HISTORIC) == 1550
    assert max_current(TRI_HISTORIC) == 3
    assert mean_voltage(TRI_HISTORIC) is None


def test_helpers_on_single_phase() -> None:
    """One phase: every combined value is that phase's value."""
    assert not is_three_phase(MONO_STANDARD)
    assert total_apparent_power(MONO_STANDARD) == 1189
    assert max_current(MONO_STANDARD) == 5
    assert mean_voltage(MONO_STANDARD) == 230


def test_meter_type_flag_wins() -> None:
    """counter.type 2 marks a three-phase meter even before phases arrive."""
    assert is_three_phase({"counter": {"type": 2}})
    assert not is_three_phase({"counter": {"type": 1}})
    assert not is_three_phase({})


@pytest.mark.parametrize(
    "phases",
    [
        [{"app": 400}, {"app": 500}, {}],  # one phase missing its value
        [{"app": 400}, {"app": "n/a"}, {"app": 500}],  # invalid value
        [{"app": 400}, None, {"app": 500}],  # malformed entry
        [],
    ],
)
def test_no_partial_total(phases) -> None:
    """A missing phase gives no total rather than the sum of the others."""
    data = {"consumption": {"phases": phases}}
    assert phase_values(data, "app") is None
    assert total_apparent_power(data) is None


# ------------------------------------------------------------- integration


@pytest.mark.parametrize(
    ("rest_teleinfo", "expected", "aggregated"),
    [
        (TRI_STANDARD, {"apparent_power": "1551", "estimated_import_power": "1473", "current": "3", "voltage": "229.3"}, True),
        (TRI_HISTORIC, {"apparent_power": "1550", "estimated_import_power": "1472", "current": "3", "voltage": "unavailable"}, True),
        (MONO_STANDARD, {"apparent_power": "1189", "estimated_import_power": "1130", "current": "5", "voltage": "230"}, False),
    ],
    ids=["tri-standard", "tri-historic", "mono-standard"],
)
async def test_combined_sensors(
    hass: HomeAssistant, init_integration: MockConfigEntry, rest_teleinfo: dict, expected: dict, aggregated: bool
) -> None:
    """Existing entities show the whole meter; single-phase values are unchanged."""
    await publish(hass, rest_teleinfo)
    for key, value in expected.items():
        state = hass.states.get(entity_id(hass, init_integration, key))
        assert state.state == value, key
        if aggregated and value != "unavailable":
            assert "phase_aggregation" in state.attributes, key
        else:
            assert "phase_aggregation" not in state.attributes, key


# ---------------------------------------------------------- per-phase sensors

PHASE_KEYS = [f"{prefix}_l{n}" for prefix in ("apparent_power", "current", "voltage") for n in (1, 2, 3)]


def phase_entity_id(hass: HomeAssistant, entry: MockConfigEntry, key: str) -> str | None:
    return er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_{key}")


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_phase_sensors_three_phase_standard(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """Standard mode: power, current and voltage for each phase."""
    await publish(hass, TRI_STANDARD)
    values = {key: hass.states.get(phase_entity_id(hass, init_integration, key)).state for key in PHASE_KEYS}
    assert values == {
        "apparent_power_l1": "404", "apparent_power_l2": "561", "apparent_power_l3": "586",
        "current_l1": "2", "current_l2": "2", "current_l3": "3",
        "voltage_l1": "232", "voltage_l2": "227", "voltage_l3": "229",
    }


async def test_phase_sensors_disabled_by_default(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """They update every second: created, but only recorded once enabled."""
    registry = er.async_get(hass)
    for key in PHASE_KEYS:
        entry = registry.async_get(phase_entity_id(hass, init_integration, key))
        assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION, key


@pytest.mark.parametrize("rest_teleinfo", [TRI_HISTORIC])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_phase_sensors_three_phase_historic(
    hass: HomeAssistant, init_integration: MockConfigEntry, rest_teleinfo: dict
) -> None:
    """Historic mode sends per-phase current only: no power or voltage entities."""
    await publish(hass, TRI_HISTORIC)
    created = {key for key in PHASE_KEYS if phase_entity_id(hass, init_integration, key)}
    assert created == {"current_l1", "current_l2", "current_l3"}
    assert hass.states.get(phase_entity_id(hass, init_integration, "current_l2")).state == "3"


@pytest.mark.parametrize("rest_teleinfo", [MONO_STANDARD])
async def test_no_phase_sensors_on_single_phase(
    hass: HomeAssistant, init_integration: MockConfigEntry, rest_teleinfo: dict
) -> None:
    await publish(hass, MONO_STANDARD)
    assert not [key for key in PHASE_KEYS if phase_entity_id(hass, init_integration, key)]


REST_WITHOUT_PHASES = {**TRI_STANDARD, "counter": {"state": "ok", "id": "000000000000"}, "consumption": {}}


@pytest.mark.parametrize("rest_teleinfo", [REST_WITHOUT_PHASES])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_phase_sensors_added_from_mqtt(
    hass: HomeAssistant, init_integration: MockConfigEntry, rest_teleinfo: dict
) -> None:
    """If REST did not reveal the meter type, the first MQTT message does."""
    assert not [key for key in PHASE_KEYS if phase_entity_id(hass, init_integration, key)]

    await publish(hass, TRI_STANDARD)
    await hass.async_block_till_done()
    assert all(phase_entity_id(hass, init_integration, key) for key in PHASE_KEYS)
    assert hass.states.get(phase_entity_id(hass, init_integration, "apparent_power_l3")).state == "586"


# ------------------------------------------------------------- imbalance


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (TRI_STANDARD, 21.9),  # power 404/561/586 VA: mean 517, L1 is 113 VA below
        (TRI_HISTORIC, 28.6),  # current 2/3/2 A: whole amperes, coarse
        ({"counter": {"type": 2}, "consumption": {"phases": [{"app": 500}] * 3}}, 0),
        ({"counter": {"type": 2}, "consumption": {"phases": [{"app": 0}] * 3}}, 0),
        (MONO_STANDARD, None),
    ],
    ids=["power", "current", "balanced", "no-load", "single-phase"],
)
def test_phase_imbalance(data, expected) -> None:
    assert phase_imbalance(data) == expected


@pytest.mark.parametrize(
    ("rest_teleinfo", "value", "basis"),
    [(TRI_STANDARD, "21.9", "apparent_power"), (TRI_HISTORIC, "28.6", "current")],
    ids=["standard", "historic"],
)
async def test_imbalance_sensor(
    hass: HomeAssistant, init_integration: MockConfigEntry, rest_teleinfo: dict, value: str, basis: str
) -> None:
    """Enabled by default on three-phase meters, with the measure it used."""
    await publish(hass, rest_teleinfo)
    state = hass.states.get(phase_entity_id(hass, init_integration, "phase_imbalance"))
    assert state.state == value
    assert state.attributes["basis"] == basis
    assert state.attributes["unit_of_measurement"] == "%"


@pytest.mark.parametrize("rest_teleinfo", [MONO_STANDARD])
async def test_no_imbalance_sensor_on_single_phase(
    hass: HomeAssistant, init_integration: MockConfigEntry, rest_teleinfo: dict
) -> None:
    await publish(hass, MONO_STANDARD)
    assert phase_entity_id(hass, init_integration, "phase_imbalance") is None


# ------------------------------------------------------- subscription usage


def with_phase_power(data: dict, *watts: int) -> dict:
    result = json.loads(json.dumps(data))
    result["consumption"]["phases"] = [{"app": va, "iinst": round(va / 230)} for va in watts]
    return result


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        # 9 kVA three-phase: 3 kVA per phase; L3 at 586 VA.
        (TRI_STANDARD, (19.5, 3, "apparent_power")),
        # Historic: 3 A on L2 against 15 A (9 kVA / 3 on a 200 V basis), in VA at 230 V.
        (TRI_HISTORIC, (23, 2, "current")),
        (MONO_STANDARD, None),
        ({"counter": {"type": 2}, "consumption": {"phases": [{"app": 500}] * 3}}, None),  # no subscription
    ],
    ids=["standard", "historic", "single-phase", "no-subscription"],
)
def test_subscription_usage(data, expected) -> None:
    assert subscription_usage_detail(data) == expected


@pytest.mark.parametrize(
    ("watts", "value", "zone"),
    [
        ((404, 561, 586), "19.5", "normal"),
        ((404, 561, 3500), "116.7", "tolerated"),  # over 3 kVA, under 130 %
        ((404, 561, 4200), "140", "cut_possible"),  # the meter may cut
    ],
)
async def test_subscription_usage_sensor(
    hass: HomeAssistant, init_integration: MockConfigEntry, watts: tuple, value: str, zone: str
) -> None:
    """The most loaded phase against its third of the subscription, whatever the total."""
    await publish(hass, with_phase_power(TRI_STANDARD, *watts))
    state = hass.states.get(phase_entity_id(hass, init_integration, "subscription_usage"))
    assert state.state == value
    assert state.attributes["zone"] == zone
    assert state.attributes["phase"] == 3
    assert state.attributes["phases_usage"][2] == float(value)
    assert len(state.attributes["phases_usage"]) == 3
    assert state.attributes["tolerated_usage"] == 130


@pytest.mark.parametrize("rest_teleinfo", [MONO_STANDARD])
async def test_no_subscription_usage_on_single_phase(
    hass: HomeAssistant, init_integration: MockConfigEntry, rest_teleinfo: dict
) -> None:
    await publish(hass, MONO_STANDARD)
    assert phase_entity_id(hass, init_integration, "subscription_usage") is None


def test_phase_usages() -> None:
    """Each phase against a third of 9 kVA; historic mode from the current."""
    assert phase_usages(TRI_STANDARD) == ([13.5, 18.7, 19.5], "apparent_power")
    assert phase_usages(TRI_HISTORIC) == ([15.3, 23, 15.3], "current")
    assert phase_usages(MONO_STANDARD) is None


# ------------------------------------------------------ subscribed power


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (TRI_STANDARD, (9, "psous")),
        (TRI_HISTORIC, (9, "isous")),  # 15 A per phase x 200 V x 3
        ({"counter": {"type": 1, "isous": 30}, "consumption": {"phases": [{"iinst": 3}]}}, (6, "isous")),
        ({"counter": {"type": 1, "isous": 60}, "consumption": {"phases": [{"iinst": 3}]}}, (12, "isous")),
        ({"counter": {"type": 1}}, None),
    ],
    ids=["standard", "historic-three-phase", "historic-6kVA", "historic-12kVA", "unknown"],
)
def test_subscribed_power(data, expected) -> None:
    assert subscribed_power_detail(data) == expected


@pytest.mark.parametrize("rest_teleinfo", [TRI_HISTORIC])
async def test_subscribed_power_in_historic_mode(
    hass: HomeAssistant, init_integration: MockConfigEntry, rest_teleinfo: dict
) -> None:
    """The card and the gauge get a subscription in historic mode too."""
    await publish(hass, TRI_HISTORIC)
    state = hass.states.get(entity_id(hass, init_integration, "subscribed_power"))
    assert state.state == "9"
    assert state.attributes["basis"] == "subscribed_current"
