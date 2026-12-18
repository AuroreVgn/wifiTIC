"""REST history: mapping REST series to the native index sensors."""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.components.recorder.models import StatisticData, StatisticMeanType, StatisticMetaData
from homeassistant.components.recorder import Recorder, get_instance
from homeassistant.components.recorder.statistics import async_import_statistics, statistics_during_period
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.recorder.common import async_wait_recording_done

from custom_components.wifitic.const import DOMAIN
from custom_components.wifitic.history import _native_target_key

from .conftest import entity_id, publish, setup_entry, with_counters


@pytest.mark.parametrize(
    ("label", "key"),
    [
        ("Heures creuses jour normal", "index_1"),
        ("Heures pleines jour normal", "index_2"),
        ("Heures creuses sobriété", "index_3"),
        ("Heures pleines sobriété", "index_4"),
        ("Heures creuses pointe", "index_3"),
        ("HEURES PLEINES POINTE", "index_4"),
        ("Production", "production_index"),
    ],
)
def test_zen_flex_labels(label: str, key: str) -> None:
    """Accented labels match too: "sobriété" used to be read as "sobri t"."""
    assert _native_target_key(label) == key


@pytest.mark.parametrize(
    ("label", "periods", "key"),
    [
        ("Toutes heures", ["Toutes heures"], "index_1"),  # Base
        ("Heures pleines", ["Heures creuses", "Heures pleines"], "index_2"),  # HP/HC
        ("Index 7", [f"Index {n}" for n in range(1, 11)], "index_7"),  # custom contract
        ("Heures Creuses", ["heures creuses", "Heures pleines"], "index_1"),  # case, accents
        ("Toutes heures", ["Heures creuses", "Heures pleines"], None),  # day from an older contract
        ("Heures creuses", ["Heures creuses", "Heures creuses"], None),  # ambiguous
        ("Toutes heures", None, None),  # firmware without /rest/teleinfo/periods
        ("Heures creuses sobriété", None, "index_3"),  # Zen Flex fallback still works
        ("Production", ["Toutes heures"], "production_index"),
    ],
)
def test_contract_period_labels(label: str, periods, key) -> None:
    """Series map to the index sensor named after the same period."""
    assert _native_target_key(label, periods) == key


# ------------------------------------------------------------ services

HISTORY_DAY = "2026-12-08"


@pytest.fixture
def history_rest(mock_rest):
    """One completed day of Base history: 1000 W for 24 h."""
    mock_rest.get(
        "http://wifitic.test/rest/data/2026/342",
        json=json.loads((Path(__file__).parent / "fixtures" / "rest_data_day_base_synthetic.json").read_text()),
    )
    return mock_rest


@pytest.fixture
async def base_meter(hass: HomeAssistant, history_rest, config_entry: MockConfigEntry, mqtt_teleinfo: dict):
    """A Base-contract meter whose index sensor has a state."""
    await hass.config.async_set_time_zone("Europe/Paris")
    await setup_entry(hass, config_entry)
    await publish(hass, with_counters(mqtt_teleinfo, 43414118))
    return config_entry


@pytest.mark.freeze_time("2026-12-10T12:00:00+01:00")
async def test_preview_matches_base_series(hass: HomeAssistant, base_meter: MockConfigEntry) -> None:
    response = await hass.services.async_call(
        DOMAIN, "preview_history", {"start_date": HISTORY_DAY, "end_date": HISTORY_DAY},
        blocking=True, return_response=True,
    )
    assert response["contract_periods"] == ["Toutes heures"]
    [series] = response["historical_series"]
    assert series["source"] == "Toutes heures"
    assert series["mapping"] == "matched"
    assert series["target_entity_id"] == entity_id(hass, base_meter, "index_1")


async def import_native_rows(hass: HomeAssistant, statistic_id: str, rows: list[tuple[str, float, float]]) -> None:
    """Hourly statistics as the recorder would have compiled them from the sensor."""
    async_import_statistics(
        hass,
        StatisticMetaData(
            mean_type=StatisticMeanType.NONE, has_sum=True, name=None, source="recorder",
            statistic_id=statistic_id, unit_class="energy", unit_of_measurement="Wh",
        ),
        [StatisticData(start=dt_util.parse_datetime(start), state=state, sum=total) for start, state, total in rows],
    )
    await async_wait_recording_done(hass)


@pytest.mark.freeze_time("2026-12-10T12:00:00+01:00")
async def test_merge_dry_run_on_base(hass: HomeAssistant, base_meter: MockConfigEntry) -> None:
    """The Base series is prepared for the index sensor; nothing is written."""
    index = entity_id(hass, base_meter, "index_1")
    # Native history starts at midnight on 9 December.
    await import_native_rows(hass, index, [
        ("2026-12-09T00:00:00+01:00", 43_400_000, 0),
        ("2026-12-09T01:00:00+01:00", 43_401_000, 1_000),
    ])

    response = await hass.services.async_call(
        DOMAIN, "merge_native_energy_history", {"start_date": HISTORY_DAY, "end_date": HISTORY_DAY},
        blocking=True, return_response=True,
    )
    assert response["dry_run"] is True
    [tariff] = response["tariffs"]
    assert tariff["tariff"] == "Toutes heures"
    assert tariff["statistic_id"] == index
    assert tariff["status"] == "ready"
    # 1000 W from 00:00 to 23:50: the last sample is not extrapolated.
    assert tariff["historical_wh"] == pytest.approx(23_833.33, abs=0.01)


@pytest.mark.freeze_time("2026-12-10T12:00:00+01:00")
async def test_merge_writes_history_before_native_rows(hass: HomeAssistant, base_meter: MockConfigEntry) -> None:
    """History is inserted before the native rows, whose sums move up by the same energy."""
    index = entity_id(hass, base_meter, "index_1")
    await import_native_rows(hass, index, [
        ("2026-12-09T00:00:00+01:00", 43_400_000, 0),
        ("2026-12-09T01:00:00+01:00", 43_401_000, 1_000),
    ])

    response = await hass.services.async_call(
        DOMAIN, "merge_native_energy_history",
        {"start_date": HISTORY_DAY, "end_date": HISTORY_DAY, "confirm_write": True},
        blocking=True, return_response=True,
    )
    assert response["written"] is True
    await async_wait_recording_done(hass)

    rows = (await get_instance(hass).async_add_executor_job(
        statistics_during_period, hass, dt_util.parse_datetime("2026-12-07T00:00:00+01:00"),
        None, {index}, "hour", None, {"state", "sum"},
    ))[index]
    sums = {dt_util.as_local(dt_util.utc_from_timestamp(row["start"])).strftime("%d %H:%M"): row["sum"] for row in rows}
    history_wh = 23_833.33
    assert len(sums) == 24 + 2
    assert sums["08 00:00"] == pytest.approx(1_000, abs=0.01)
    assert sums["08 23:00"] == pytest.approx(history_wh, abs=0.01)
    # Native rows keep their hourly changes, on top of the merged history.
    assert sums["09 00:00"] == pytest.approx(history_wh, abs=0.01)
    assert sums["09 01:00"] == pytest.approx(history_wh + 1_000, abs=0.01)


@pytest.mark.freeze_time("2026-12-10T12:00:00+01:00")
async def test_rejected_import_shifts_no_sums(hass: HomeAssistant, base_meter: MockConfigEntry) -> None:
    """If the recorder rejects the history, the native sums must stay as they are."""
    index = entity_id(hass, base_meter, "index_1")
    await import_native_rows(hass, index, [("2026-12-09T00:00:00+01:00", 43_400_000, 0)])

    with (
        patch(
            "homeassistant.components.recorder.statistics.async_import_statistics",
            side_effect=HomeAssistantError("rejected"),
        ),
        patch.object(Recorder, "async_adjust_statistics") as adjust,
        pytest.raises(HomeAssistantError),
    ):
        await hass.services.async_call(
            DOMAIN, "merge_native_energy_history",
            {"start_date": HISTORY_DAY, "end_date": HISTORY_DAY, "confirm_write": True},
            blocking=True, return_response=True,
        )
    adjust.assert_not_called()


CUSTOM_CONTRACT = {"name": "Contrat personnalisé", "periods": [f"Index {n}" for n in range(1, 11)]}


@pytest.mark.parametrize("rest_periods", [CUSTOM_CONTRACT])
@pytest.mark.freeze_time("2026-12-10T12:00:00+01:00")
async def test_preview_lists_every_index_sensor(
    hass: HomeAssistant, base_meter: MockConfigEntry, rest_periods: dict
) -> None:
    """A custom contract has up to 10 indexes; the preview used to stop at 6."""
    response = await hass.services.async_call(
        DOMAIN, "preview_history", {"start_date": HISTORY_DAY, "end_date": HISTORY_DAY},
        blocking=True, return_response=True,
    )
    listed = {item["unique_id"].removeprefix(f"{base_meter.entry_id}_") for item in response["available_mqtt_entities"]}
    assert {f"index_{n}" for n in range(1, 11)} <= listed
