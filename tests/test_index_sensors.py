"""One index sensor per contract period."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry, load_json_object_fixture

from custom_components.wifitic.const import DOMAIN


def index_keys(hass: HomeAssistant, entry: MockConfigEntry) -> list[str]:
    prefix = f"{entry.entry_id}_index_"
    return sorted(
        e.unique_id.removeprefix(f"{entry.entry_id}_")
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if e.platform == DOMAIN and e.unique_id.startswith(prefix)
    )


async def test_base_contract_has_one_index(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """Base has a single period: no index_2-4 left unavailable."""
    assert index_keys(hass, init_integration) == ["index_1"]


@pytest.mark.parametrize("rest_periods", [{"name": "HP/HC", "periods": ["Heures creuses", "Heures pleines"]}])
async def test_one_index_per_period(hass: HomeAssistant, init_integration: MockConfigEntry, rest_periods) -> None:
    assert index_keys(hass, init_integration) == ["index_1", "index_2"]


@pytest.mark.parametrize("rest_periods", [{"name": "", "periods": []}])
async def test_more_counters_than_periods(
    hass: HomeAssistant, init_integration: MockConfigEntry, rest_periods
) -> None:
    """Without periods, the meter's counters give the number of indexes."""
    assert index_keys(hass, init_integration) == ["index_1"]


NO_COUNTERS = load_json_object_fixture("rest_teleinfo_tri_standard.json")
NO_COUNTERS["consumption"]["counters"] = []


@pytest.mark.parametrize(("rest_periods", "rest_teleinfo"), [({"name": "", "periods": []}, NO_COUNTERS)])
async def test_fallback_when_nothing_is_known(
    hass: HomeAssistant, init_integration: MockConfigEntry, rest_periods, rest_teleinfo
) -> None:
    """Neither periods nor counters at startup: the 4 usual indexes, as before."""
    assert index_keys(hass, init_integration) == ["index_1", "index_2", "index_3", "index_4"]
