"""Active power measured from the energy index."""
from __future__ import annotations

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry

from custom_components.wifitic.active_power import ActivePowerWindow

from .conftest import entity_id, publish, with_counters


def feed(window: ActivePowerWindow, watts: float, seconds: int, *, start: float = 0, index: int = 1000,
         va: float = 1500, step: int = 10, shape=1) -> int:
    """Readings every `step` seconds at a constant power; returns the last index."""
    for elapsed in range(0, seconds + 1, step):
        last = index + round(watts * elapsed / 3600)
        window.add(start + elapsed, last, va, shape)
    return last


# ------------------------------------------------------------------ window


def test_power_once_window_is_full() -> None:
    window = ActivePowerWindow(window=120)
    feed(window, 1200, 110)
    assert window.power is None  # 110 s of data: not a full window yet
    feed(window, 1200, 120)
    assert window.power == 1200


def test_power_follows_the_last_window() -> None:
    window = ActivePowerWindow(window=120)
    last = feed(window, 1200, 120)
    feed(window, 600, 120, start=130, index=last)
    assert window.power == 600


def test_resolution_is_one_watt_hour_per_window() -> None:
    """1 Wh in 2 minutes is 30 W: the smallest step the sensor can show."""
    window = ActivePowerWindow(window=120)
    window.add(0, 1000, 100)
    window.add(120, 1001, 100)
    assert window.power == 30


@pytest.mark.parametrize(
    ("time", "index", "shape"),
    [
        (400, 1100, 1),  # gap longer than the window
        (130, 900, 1),  # index went down
        (130, 1100, 2),  # another set of tariff indexes
        (100, 1100, 1),  # clock went back
    ],
    ids=["gap", "index-down", "contract-change", "clock-back"],
)
def test_window_restarts(time: float, index: int, shape) -> None:
    window = ActivePowerWindow(window=120)
    feed(window, 1200, 120)
    assert window.power == 1200
    window.add(time, index, 1500, shape)
    assert window.power is None


def test_same_time_reading_replaces_the_previous_one() -> None:
    window = ActivePowerWindow(window=120)
    last = feed(window, 1200, 120)
    window.add(120, last + 1, 1500, 1)
    assert window.power == 1230  # 41 Wh over 120 s, window kept


def test_missing_index_is_ignored() -> None:
    window = ActivePowerWindow(window=120)
    feed(window, 1200, 120)
    window.add(125, None, 1500, 1)
    assert window.power == 1200


# ------------------------------------------------------------- integration


@pytest.mark.freeze_time("2026-12-10T12:00:00+00:00")
async def test_measured_power_sensor(
    hass: HomeAssistant, init_integration: MockConfigEntry, mqtt_teleinfo: dict, freezer: FrozenDateTimeFactory
) -> None:
    """Unavailable for the first 2 minutes, then the index slope in W."""
    sensor = entity_id(hass, init_integration, "measured_import_power")
    for elapsed in range(0, 121, 10):
        if elapsed:
            freezer.tick(10)
        await publish(hass, with_counters(mqtt_teleinfo, 43_414_000 + round(1200 * elapsed / 3600)))
        if elapsed < 120:
            assert hass.states.get(sensor).state == "unavailable"

    state = hass.states.get(sensor)
    assert state.state == "1200"
    assert state.attributes["unit_of_measurement"] == "W"
    assert state.attributes["resolution_w"] == 30


# ------------------------------------------------------------ power factor


@pytest.mark.parametrize(
    ("watts", "va", "expected"),
    [
        (1200, 1500, 0.8),
        (1500, 1500, 1.0),
        (1530, 1500, 1.0),  # index steps can overshoot: capped at 1
        (0, 1500, 0.0),
        (1200, 0, None),  # no apparent power: no ratio
    ],
)
def test_power_factor(watts: float, va: float, expected) -> None:
    window = ActivePowerWindow(window=120)
    feed(window, watts, 120, va=va)
    assert window.power_factor == expected


def test_power_factor_needs_every_apparent_power() -> None:
    window = ActivePowerWindow(window=120)
    feed(window, 1200, 120)
    window.add(130, 1045, None, 1)
    assert window.power_factor is None


@pytest.mark.freeze_time("2026-12-10T12:00:00+00:00")
async def test_power_factor_sensor_uses_all_phases(
    hass: HomeAssistant, init_integration: MockConfigEntry, mqtt_teleinfo: dict, freezer: FrozenDateTimeFactory
) -> None:
    """1200 W against 1551 VA, the total of the three phases (404 + 561 + 586)."""
    for elapsed in range(0, 121, 10):
        if elapsed:
            freezer.tick(10)
        await publish(hass, with_counters(mqtt_teleinfo, 43_414_000 + round(1200 * elapsed / 3600)))

    state = hass.states.get(entity_id(hass, init_integration, "power_factor"))
    assert state.state == "0.77"
    assert state.attributes["device_class"] == "power_factor"
