from __future__ import annotations
from dataclasses import dataclass
import re
from homeassistant.util import dt as dt_util
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.event import async_track_time_change
from homeassistant.core import callback
from typing import Callable, Any
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.const import PERCENTAGE, UnitOfElectricCurrent, UnitOfElectricPotential, UnitOfEnergy, UnitOfPower
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .active_power import ActivePowerWindow
from .entity import WiFiTICEntity
from .const import DATA_MQTT, DATA_COORDINATOR
from .phases import TOLERATED_USAGE, imbalance_basis, is_three_phase, max_current, mean_voltage, phase_count, phase_imbalance, phase_usages, phase_value, subscribed_power, subscribed_power_detail, subscription_usage, subscription_usage_detail, total_apparent_power

@dataclass(frozen=True)
class Desc:
    key: str; name: str; fn: Callable[[dict], Any]; unit: str | None = None; device_class: SensorDeviceClass | None = None; state_class: SensorStateClass | None = None; category: EntityCategory | None = None; enabled_default: bool = True

def path(*parts):
    def get(data):
        cur=data
        try:
            for p in parts: cur=cur[p]
            return cur
        except (KeyError, IndexError, TypeError): return None
    return get

# The Linky/WiFiTIC firmware reports contract code 11 for EDF Zen Flex.
# REST is consulted for the contract only; live values remain MQTT-only.
CONTRACT_NAMES = {0: "Non défini", 1: "Base", 2: "Heures pleines / Heures creuses", 3: "EJP", 4: "Tempo", 5: "Production", 6: "Zen", 7: "Zen+", 8: "Super-creuses", 9: "Week-end", 10: "Beaux jours", 11: "Zen Flex", 255: "Contrat personnalisé"}

def contract_name(data):
    counter = data.get("counter") if isinstance(data, dict) else None
    if not isinstance(counter, dict):
        counter = {}
    code = counter.get("contract")
    for key in ("customContrat", "contractName", "contrat", "contractLabel"):
        label = counter.get(key) or data.get(key)
        if isinstance(label, str) and label.strip():
            return label.strip()
    try:
        return CONTRACT_NAMES.get(int(code), f"Contrat inconnu ({code})") if code is not None else None
    except (TypeError, ValueError):
        return str(code) if code is not None else None

def tariff_icon(period):
    if not isinstance(period, str):
        return "mdi:calendar-clock"
    p = period.casefold()
    if "creuse" in p or "hc" == p.strip():
        return "mdi:moon-waning-crescent"
    if "pleine" in p or "hp" == p.strip():
        return "mdi:white-balance-sunny"
    return "mdi:calendar-clock"

MQTT_ONLY_KEYS = frozenset({"apparent_power", "estimated_import_power", "current", "voltage", "injected_power", "production_index", "consumption_today", "production_today", "tariff_period", "supplier_today", "supplier_tomorrow"})

# How each combined sensor merges phases; shown as a fixed attribute on
# three-phase meters so the value is not mistaken for a single phase.
PHASE_AGGREGATION = {"apparent_power": "sum", "estimated_import_power": "sum", "current": "max", "voltage": "mean"}

# Per-phase sensors: (key prefix, payload field, name, unit, device class).
PHASE_FIELDS = (
    ("apparent_power", "app", "Puissance apparente phase {n}", "VA", SensorDeviceClass.APPARENT_POWER),
    ("current", "iinst", "Intensité phase {n}", UnitOfElectricCurrent.AMPERE, SensorDeviceClass.CURRENT),
    ("voltage", "voltage", "Tension phase {n}", UnitOfElectricPotential.VOLT, SensorDeviceClass.VOLTAGE),
)
PHASE_KEY = re.compile(r"_l[1-3]$")


def phase_descs(data) -> list[Desc]:
    """Per-phase sensors a three-phase payload can feed; none for single-phase.

    A field the meter does not send (per-phase power and voltage in historic
    mode) gets no entity. They update about every second, so they are
    disabled by default: users who diagnose phases enable them.
    """
    if not is_three_phase(data):
        return []
    descs = []
    for index in range(phase_count(data)):
        for prefix, field, name, unit, device_class in PHASE_FIELDS:
            if phase_value(data, field, index) is not None:
                descs.append(Desc(
                    f"{prefix}_l{index + 1}", name.format(n=index + 1),
                    lambda data, field=field, index=index: phase_value(data, field, index),
                    unit, device_class, SensorStateClass.MEASUREMENT, enabled_default=False,
                ))
    # One summary value, enabled by default, for users who will not look at
    # each phase.
    if imbalance_basis(data) is not None:
        descs.append(Desc("phase_imbalance", "Déséquilibre entre phases", phase_imbalance,
                          PERCENTAGE, None, SensorStateClass.MEASUREMENT))
    # Each phase is limited to its share of the subscription: the most
    # loaded one is what trips the meter, whatever the total.
    if subscription_usage(data) is not None:
        descs.append(Desc("subscription_usage", "Utilisation de la puissance souscrite", subscription_usage,
                          PERCENTAGE, None, SensorStateClass.MEASUREMENT))
    return descs


def is_mqtt_only(key: str) -> bool:
    """Live values read from MQTT only, never from the 5-minute REST poll."""
    return key in MQTT_ONLY_KEYS or key.startswith("index_") or key in ("phase_imbalance", "subscription_usage") or PHASE_KEY.search(key) is not None


DESCS = [
 # On a three-phase meter these combine all phases (see phases.py); with a
 # single phase they are that phase's value, as before.
 Desc("apparent_power","Puissance apparente soutirée",total_apparent_power,"VA",SensorDeviceClass.APPARENT_POWER,SensorStateClass.MEASUREMENT),
 Desc("estimated_import_power","Puissance soutirée du réseau (estimée)",lambda data: round(value * 0.95) if (value := total_apparent_power(data)) is not None else None,UnitOfPower.WATT,SensorDeviceClass.POWER,SensorStateClass.MEASUREMENT),
 Desc("current","Intensité instantanée",max_current,UnitOfElectricCurrent.AMPERE,SensorDeviceClass.CURRENT,SensorStateClass.MEASUREMENT),
 Desc("voltage","Tension réseau",mean_voltage,UnitOfElectricPotential.VOLT,SensorDeviceClass.VOLTAGE,SensorStateClass.MEASUREMENT),
 Desc("injected_power","Puissance injectée sur le réseau",path("production","pprod"),UnitOfPower.WATT,SensorDeviceClass.POWER,SensorStateClass.MEASUREMENT),
 Desc("production_index","Index énergie injectée au réseau",path("production","counter"),UnitOfEnergy.WATT_HOUR,SensorDeviceClass.ENERGY,SensorStateClass.TOTAL_INCREASING),
 Desc("tariff_period","Période tarifaire",path("consumption","runningPeriod")),
 Desc("tic_state","État de la téléinformation",path("counter","state")),
 Desc("subscribed_power","Puissance souscrite au contrat",subscribed_power,"kVA"),
 Desc("cutoff_power","Seuil de coupure Linky",path("counter","pcoup"),"kVA"),
 Desc("supplier_today","Profil tarifaire fournisseur aujourd’hui",path("consumption","currentDaySupplier")),
 Desc("supplier_tomorrow","Profil tarifaire fournisseur demain",path("consumption","nextDaySupplier")),
]

FALLBACK_INDEX_COUNT = 4

async def async_setup_entry(hass, entry, async_add_entities):
    store=hass.data["wifitic"][entry.entry_id]; mqtt=store[DATA_MQTT]; coord=store[DATA_COORDINATOR]
    entities=[MQTTSensor(entry,mqtt,coord,d) for d in DESCS]
    phases=PhaseSensors(entry,mqtt,coord,async_add_entities)
    entities += phases.new_entities((coord.data or {}).get("teleinfo") or {}) + phases.new_entities(mqtt.data)
    entry.async_on_unload(mqtt.add_listener(phases.on_mqtt))
    periods=(coord.data or {}).get("periods",{}).get("periods",[])
    # One index sensor per contract period (Base: 1, HP/HC: 2, Tempo: 6...).
    # Only when neither the periods nor the counters are known yet, fall
    # back to 4 so that the usual contracts still get their sensors. MQTT data
    # may not have arrived yet: the REST payload gives the counters too.
    counters=max(len(consumption_counters(source) or []) for source in (mqtt.data, (coord.data or {}).get("teleinfo") or {}))
    count=max(len(periods), counters) or FALLBACK_INDEX_COUNT
    for i in range(count): entities.append(IndexSensor(entry,mqtt,coord,i,periods[i] if i < len(periods) else f"Index {i+1}"))
    entities += [MQTTDailySensor(entry,mqtt,"consumption_today","Énergie soutirée aujourd'hui",consumption_total,consumption_counter_count), MQTTDailySensor(entry,mqtt,"production_today","Énergie injectée aujourd'hui",path("production", "counter"))]
    window=ActivePowerWindow()
    # Registered before the entities' own listeners, so they read the
    # window after it has taken the new reading.
    entry.async_on_unload(mqtt.add_listener(lambda: window.add(
        dt_util.utcnow().timestamp(), consumption_total(mqtt.data),
        total_apparent_power(mqtt.data), consumption_counter_count(mqtt.data))))
    entities += [MeasuredPowerSensor(entry,mqtt,window), PowerFactorSensor(entry,mqtt,window)]
    entities += [ContractRESTSensor(entry,mqtt,coord)]
    entities += [RESTSensor(entry,mqtt,coord,"crc_ok","Trames TIC valides",lambda d:d.get("debug",{}).get("crcOk"),True), RESTSensor(entry,mqtt,coord,"crc_error","Erreurs de transmission TIC (CRC)",lambda d:d.get("debug",{}).get("crcError"),True)]
    async_add_entities(entities)

class PhaseSensors:
    """Create per-phase sensors once a payload shows a three-phase meter.

    REST usually tells at setup; if it did not (REST down, older firmware),
    the first three-phase MQTT message adds them.
    """

    def __init__(self, entry, mqtt, coord, async_add_entities):
        self._entry, self._mqtt, self._coord = entry, mqtt, coord
        self._add = async_add_entities
        self._known: set[str] = set()

    def new_entities(self, data) -> list:
        entities = []
        for desc in phase_descs(data):
            if desc.key not in self._known:
                self._known.add(desc.key)
                entities.append(MQTTSensor(self._entry, self._mqtt, self._coord, desc))
        return entities

    @callback
    def on_mqtt(self):
        if entities := self.new_entities(self._mqtt.data):
            self._add(entities)


class MQTTSensor(WiFiTICEntity, SensorEntity):
    def __init__(self,entry,mqtt,coord,desc):
        WiFiTICEntity.__init__(self,entry,mqtt); self.coord=coord; self.d=desc; self._attr_unique_id=f"{entry.entry_id}_{desc.key}"; self._attr_name=desc.name; self._attr_native_unit_of_measurement=desc.unit; self._attr_device_class=desc.device_class; self._attr_state_class=desc.state_class; self._attr_entity_registry_enabled_default=desc.enabled_default
    @property
    def available(self):
        if is_mqtt_only(self.d.key):
            return self._mqtt.online is not False and self.d.fn(self._mqtt.data) is not None
        return self.coord.last_update_success and (self.d.fn(self._mqtt.data) is not None or self.d.fn((self.coord.data or {}).get("teleinfo") or {}) is not None)

    @property
    def native_value(self):
        value = self.d.fn(self._mqtt.data)
        if value is not None or is_mqtt_only(self.d.key):
            return value
        return self.d.fn((self.coord.data or {}).get("teleinfo") or {})
    @property
    def icon(self):
        if self.d.key == "tariff_period":
            return tariff_icon(self.native_value)
        if self.d.key in ("supplier_today", "supplier_tomorrow"):
            return "mdi:calendar-today" if self.d.key == "supplier_today" else "mdi:calendar-arrow-right"
        icons = {
            "apparent_power": "mdi:flash-outline",
            "estimated_import_power": "mdi:transmission-tower-import",
            "injected_power": "mdi:transmission-tower-export",
            "production_index": "mdi:counter",
            "current": "mdi:current-ac",
            "voltage": "mdi:sine-wave",
            "tic_state": "mdi:check-network-outline",
            "subscribed_power": "mdi:home-lightning-bolt-outline",
            "cutoff_power": "mdi:alert-outline",
            "phase_imbalance": "mdi:scale-unbalanced",
            "subscription_usage": "mdi:gauge",
        }
        return icons.get(PHASE_KEY.sub("", self.d.key))

    @property
    def extra_state_attributes(self):
        if self.d.key in ("supplier_today", "supplier_tomorrow"):
            value = self.native_value
            return {"raw_supplier_code": value, "linky_tic_field": "NJOURF" if self.d.key == "supplier_today" else "NJOURF+1", "interpretation": f"Profil {value}" if value is not None else "Profil indisponible"}
        attributes = {}
        if self.d.key == "subscription_usage" and (detail := subscription_usage_detail(self._mqtt.data)):
            usage, phase, basis = detail
            attributes |= {
                "phase": phase,
                "phases_usage": phase_usages(self._mqtt.data)[0],
                "basis": basis,
                "tolerated_usage": TOLERATED_USAGE,
                "zone": "normal" if usage <= 100 else "tolerated" if usage <= TOLERATED_USAGE else "cut_possible",
            }
        if self.d.key == "subscribed_power" and (detail := subscribed_power_detail(self._mqtt.data)):
            # Historic mode: derived from the subscribed current.
            attributes["basis"] = {"psous": "subscribed_power", "isous": "subscribed_current"}[detail[1]]
        if self.d.key == "phase_imbalance":
            basis = imbalance_basis(self._mqtt.data)
            attributes["basis"] = {"app": "apparent_power", "iinst": "current"}.get(basis)
        if self.d.key == "estimated_import_power":
            attributes |= {"estimated_power_factor": 0.95, "estimated": True}
        if self.d.key in PHASE_AGGREGATION and is_three_phase(self._mqtt.data):
            attributes["phase_aggregation"] = PHASE_AGGREGATION[self.d.key]
        return attributes or None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self._mqtt.add_listener(self.async_write_ha_state))
        self.async_on_remove(self.coord.async_add_listener(self.async_write_ha_state))

class IndexSensor(MQTTSensor):
    def __init__(self, entry, mqtt, coord, index, name):
        # Retain stable unique IDs even when the display name is adapted.
        self._original_period_name = name
        self._tariff_index = index + 1
        d = Desc(f"index_{index+1}", f"Index énergie soutirée – {name}",
                 path("consumption", "counters", index, "value"),
                 UnitOfEnergy.WATT_HOUR, SensorDeviceClass.ENERGY,
                 SensorStateClass.TOTAL_INCREASING)
        super().__init__(entry, mqtt, coord, d)

    @property
    def name(self):
        label = self._original_period_name
        contract = path("counter", "contract")(self._mqtt.data)
        if str(contract) == "11" and isinstance(label, str):
            label = label.replace("pointe", "sobriété").replace("Pointe", "Sobriété")
        return f"Index énergie soutirée – {label}"

    @property
    def icon(self):
        return tariff_icon(self.name)

    @property
    def extra_state_attributes(self):
        # The card finds index sensors by this number: their names and
        # entity IDs depend on the contract's periods.
        return {"tariff_index": self._tariff_index}

class RESTSensor(CoordinatorEntity, WiFiTICEntity, SensorEntity):
    def __init__(self,entry,mqtt,coord,key,name,fn,diagnostic=False):
        CoordinatorEntity.__init__(self,coord); WiFiTICEntity.__init__(self,entry,mqtt); self.fn=fn; self._attr_unique_id=f"{entry.entry_id}_{key}"; self._attr_name=name
        if key.endswith("today"): self._attr_native_unit_of_measurement=UnitOfEnergy.WATT_HOUR; self._attr_device_class=SensorDeviceClass.ENERGY; self._attr_state_class=SensorStateClass.TOTAL
        if diagnostic: self._attr_entity_category=EntityCategory.DIAGNOSTIC; self._attr_entity_registry_enabled_default=False
    @property
    def available(self):
        return self.coordinator.last_update_success
    @property
    def native_value(self): return self.fn(self.coordinator.data or {})


class ContractRESTSensor(RESTSensor):
    """Contract label from REST teleinfo; firmware code 11 is Zen Flex."""
    def __init__(self, entry, mqtt, coord):
        super().__init__(entry, mqtt, coord, "contract_name", "Contrat électrique", lambda d: contract_name(d.get("teleinfo") or {}))

    @property
    def icon(self):
        return "mdi:file-document-outline"

    @property
    def extra_state_attributes(self):
        data = (self.coordinator.data or {}).get("teleinfo") or {}
        return {"contract_code": path("counter", "contract")(data)}


def _today() -> str:
    """Current date in Home Assistant's time zone, not the process time zone."""
    return dt_util.now().date().isoformat()


def consumption_total(data: dict):
    """Total of all tariff indexes, in Wh; never assume missing indexes are zero.

    The number of indexes depends on the contract (1 for Base, 2 for HP/HC,
    4 for Zen Flex, 6 for Tempo...). An invalid index invalidates the total.
    """
    counters = consumption_counters(data)
    if not counters:
        return None
    try:
        return sum(int(item["value"]) for item in counters)
    except (TypeError, ValueError, KeyError):
        return None


def consumption_counters(data: dict):
    """Tariff index list from a teleinfo payload, or None."""
    counters = path("consumption", "counters")(data)
    return counters if isinstance(counters, list) else None


def consumption_counter_count(data: dict):
    """Number of tariff indexes; a change means the total is not comparable."""
    counters = consumption_counters(data)
    return len(counters) if counters else None


class MeasuredPowerSensor(WiFiTICEntity, SensorEntity):
    """Active power from the slope of the energy index (see active_power.py).

    Unlike the estimated sensor (VA x 0.95), this is the energy actually
    counted by the meter, averaged over the window.
    """

    _attr_name = "Puissance soutirée du réseau (mesurée)"
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:transmission-tower-import"

    def __init__(self, entry, mqtt, window: ActivePowerWindow):
        WiFiTICEntity.__init__(self, entry, mqtt)
        self._window = window
        self._attr_unique_id = f"{entry.entry_id}_measured_import_power"
        self._attr_extra_state_attributes = {
            "window_seconds": window.window,
            "resolution_w": round(3600 / window.window),
        }

    @property
    def available(self):
        return self._mqtt.online is not False and self._window.power is not None

    @property
    def native_value(self):
        return self._window.power

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self._mqtt.add_listener(self.async_write_ha_state))


class PowerFactorSensor(MeasuredPowerSensor):
    """Measured active power / average apparent power, over the same window.

    The true power factor (harmonics included), not cos phi; shown as a
    ratio between 0 and 1. On three-phase meters it uses the total of all
    phases.
    """

    _attr_name = "Facteur de puissance"
    _attr_native_unit_of_measurement = None
    _attr_device_class = SensorDeviceClass.POWER_FACTOR
    _attr_icon = "mdi:angle-acute"

    def __init__(self, entry, mqtt, window: ActivePowerWindow):
        super().__init__(entry, mqtt, window)
        self._attr_unique_id = f"{entry.entry_id}_power_factor"
        self._attr_extra_state_attributes = {"window_seconds": window.window}

    @property
    def available(self):
        return self._mqtt.online is not False and self._window.power_factor is not None

    @property
    def native_value(self):
        return self._window.power_factor


class MQTTDailySensor(WiFiTICEntity, RestoreEntity, SensorEntity):
    """Daily MQTT counter delta, restored across HA restarts.

    At midnight the running total resets but the last counter baseline is retained.
    When HA was stopped across midnight, the first reading becomes the new
    baseline to avoid attributing yesterday's consumption to today.
    """

    def __init__(self, entry, mqtt, key, name, index_fn, shape_fn=None):
        WiFiTICEntity.__init__(self, entry, mqtt)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_name = name
        self._attr_native_unit_of_measurement = UnitOfEnergy.WATT_HOUR
        self._attr_device_class = SensorDeviceClass.ENERGY
        # Daily reset to 0 must be seen as a new cycle by long-term statistics;
        # with TOTAL and no last_reset, the drop would be recorded as negative.
        self._attr_state_class = SensorStateClass.TOTAL_INCREASING
        self._index_fn = index_fn
        self._shape_fn = shape_fn
        self._shape = None
        self._total = 0
        self._last_index = None
        self._day = _today()
        self._has_sample = False

    @property
    def icon(self):
        return "mdi:transmission-tower-import" if self._attr_unique_id.endswith("_consumption_today") else "mdi:transmission-tower-export"

    @property
    def native_value(self):
        return self._total if self._has_sample else None

    @property
    def available(self):
        return self._mqtt.online is not False and self._has_sample

    @property
    def extra_state_attributes(self):
        return {"counter_baseline_wh": self._last_index, "counter_day": self._day}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        old = await self.async_get_last_state()
        if old is not None:
            attrs = old.attributes
            try:
                baseline = attrs.get("counter_baseline_wh")
                self._last_index = int(baseline) if baseline is not None else None
                previous_day = attrs.get("counter_day")
                if previous_day == _today() and old.state not in (
                    "unknown", "unavailable"
                ):
                    self._total = max(0, int(float(old.state)))
                    self._has_sample = self._last_index is not None
                else:
                    # Restored from an earlier day: the old baseline would put
                    # the energy used while HA was stopped into today's total.
                    self._day = _today()
                    self._total = 0
                    self._has_sample = False
                    self._last_index = None
            except (ValueError, TypeError):
                self._last_index = None
        self.async_on_remove(self._mqtt.add_listener(self._on_mqtt))
        self.async_on_remove(async_track_time_change(
            self.hass, self._on_midnight, hour=0, minute=0, second=0
        ))
        self._on_mqtt()

    @callback
    def _on_midnight(self, _now):
        self._day = _today()
        self._total = 0
        # Retain last index so the first MQTT message after midnight counts.
        self.async_write_ha_state()

    @callback
    def _on_mqtt(self):
        value = self._index_fn(self._mqtt.data)
        if value is None:
            return
        try:
            index = int(value)
        except (TypeError, ValueError):
            return
        shape = self._shape_fn(self._mqtt.data) if self._shape_fn else None
        shape_changed = self._shape is not None and shape != self._shape
        self._shape = shape
        today = _today()
        if self._day != today:
            # No midnight callback (e.g. HA was stopped): avoid carrying
            # unobserved consumption from the previous day into today.
            self._day = today
            self._total = 0
        elif shape_changed:
            # A different set of tariff indexes (contract change) makes the
            # total incomparable with the baseline: start again from here.
            pass
        elif self._last_index is not None and index >= self._last_index:
            self._total += index - self._last_index
        self._last_index = index
        self._has_sample = True
        self.async_write_ha_state()
