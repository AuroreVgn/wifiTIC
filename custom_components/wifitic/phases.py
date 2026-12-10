"""Phase values from a WiFiTIC teleinfo payload, single- or three-phase.

The payload (REST /rest/teleinfo and MQTT <topic>/teleinfo share it) has one
entry per phase in two arrays:
- consumption.phases[i]: app (apparent power, VA), iinst (current, A), imax
- counter.phases[i]: voltage (V, standard TIC mode only)

A three-phase meter in historic TIC mode sends no per-phase power, only the
total in consumption.papp_g. counter.type is 1 for single-phase and 2 for
three-phase.

Every helper returns None rather than a partial result when a phase value is
missing, so a total is never silently computed over fewer phases.
"""
from __future__ import annotations

from typing import Any

METER_TYPE_THREE_PHASE = 2
PHASE_SECTIONS = {"app": "consumption", "iinst": "consumption", "voltage": "counter"}


def _phases(data: Any, section: str) -> list | None:
    if not isinstance(data, dict):
        return None
    part = data.get(section)
    phases = part.get("phases") if isinstance(part, dict) else None
    return phases if isinstance(phases, list) and phases else None


def _number(value: Any) -> int | float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        number = float(value)
    except ValueError:
        return None
    return int(number) if number.is_integer() else number


def phase_values(data: Any, field: str) -> list[int | float] | None:
    """One value per phase for app, iinst or voltage; None if any is missing."""
    phases = _phases(data, PHASE_SECTIONS[field])
    if phases is None:
        return None
    values = [_number(phase.get(field)) if isinstance(phase, dict) else None for phase in phases]
    return None if any(value is None for value in values) else values


def phase_value(data: Any, field: str, index: int) -> int | float | None:
    """Value of one phase (0-based index)."""
    phases = _phases(data, PHASE_SECTIONS[field])
    if phases is None or index >= len(phases) or not isinstance(phases[index], dict):
        return None
    return _number(phases[index].get(field))


def phase_count(data: Any) -> int:
    """Number of phases the payload describes."""
    if isinstance(data, dict):
        counter = data.get("counter")
        if isinstance(counter, dict) and counter.get("type") == METER_TYPE_THREE_PHASE:
            return 3
    phases = _phases(data, "consumption")
    return len(phases) if phases else 0


def is_three_phase(data: Any) -> bool:
    return phase_count(data) > 1


def total_apparent_power(data: Any) -> int | float | None:
    """Total apparent power (VA): the meter's own total if sent, else the phase sum."""
    consumption = data.get("consumption") if isinstance(data, dict) else None
    if isinstance(consumption, dict) and (total := _number(consumption.get("papp_g"))) is not None:
        return total
    values = phase_values(data, "app")
    return sum(values) if values else None


def max_current(data: Any) -> int | float | None:
    """Current of the most loaded phase (A): the one that trips the breaker first."""
    values = phase_values(data, "iinst")
    return max(values) if values else None


def mean_voltage(data: Any) -> int | float | None:
    """Mean voltage across phases (V)."""
    values = phase_values(data, "voltage")
    return _round(sum(values) / len(values)) if values else None


def _round(value: float) -> int | float:
    return int(value) if float(value).is_integer() else round(value, 1)


def imbalance_basis(data: Any) -> str | None:
    """Field used to measure imbalance: per-phase power if sent, else current.

    Current comes in whole amperes, so at low load it is a coarse measure:
    2 A against 3 A already reads as a large imbalance.
    """
    if not is_three_phase(data):
        return None
    for field in ("app", "iinst"):
        values = phase_values(data, field)
        if values and len(values) > 1:
            return field
    return None


def phase_imbalance(data: Any) -> int | float | None:
    """Largest deviation of a phase from the mean, in % of the mean.

    The common definition of phase imbalance (NEMA, for voltage; also used
    for load). 0 means a perfectly balanced load.
    """
    field = imbalance_basis(data)
    if field is None:
        return None
    values = phase_values(data, field)
    mean = sum(values) / len(values)
    if mean == 0:
        return 0
    return _round(max(abs(value - mean) for value in values) / mean * 100)


# The Linky tolerates up to 130 % of the subscription without ever cutting;
# above, it cuts after a delay that shrinks as the overload grows. On a
# three-phase meter each phase is checked against its share of the
# subscription (subscription / 3).
TOLERATED_USAGE = 130
NOMINAL_VOLTAGE = 230
# In historic TIC mode the subscription is sent as a current per phase
# (isous), derived from the subscribed power on a 200 V basis: 6 kVA gives
# 30 A single-phase, 9 kVA gives 15 A per phase on three-phase.
ISOUS_VOLTAGE = 200


def phase_usages(data: Any) -> tuple[list[int | float], str] | None:
    """Each phase as a percentage of its share of the subscription, and the basis.

    In apparent power, as the meter checks it. Standard mode: phase VA /
    (psous / 3). Historic mode, without per-phase power or psous: phase
    current x 230 V / (isous x 200 V). Three-phase meters only.
    """
    if not is_three_phase(data):
        return None
    counter = data.get("counter") if isinstance(data, dict) else None
    counter = counter if isinstance(counter, dict) else {}
    psous = _number(counter.get("psous"))
    app = phase_values(data, "app")
    if psous and psous > 0 and app:
        share = psous * 1000 / len(app)
        return [_round(va / share * 100) for va in app], "apparent_power"
    isous = _number(counter.get("isous"))
    current = phase_values(data, "iinst")
    if isous and isous > 0 and current:
        return [_round(i * NOMINAL_VOLTAGE / (isous * ISOUS_VOLTAGE) * 100) for i in current], "current"
    return None


def subscription_usage_detail(data: Any) -> tuple[int | float, int, str] | None:
    """(usage %, most loaded phase 1-3, basis) on a three-phase meter."""
    usages = phase_usages(data)
    if usages is None:
        return None
    values, basis = usages
    worst = max(range(len(values)), key=lambda i: values[i])
    return values[worst], worst + 1, basis


def subscription_usage(data: Any) -> int | float | None:
    detail = subscription_usage_detail(data)
    return detail[0] if detail else None


def subscribed_power_detail(data: Any) -> tuple[int | float, str] | None:
    """(subscribed power in kVA, basis) from psous, or from isous in historic mode.

    Standard mode sends psous (kVA). Historic mode only sends isous, the
    subscribed current per phase, derived from the subscription on a 200 V
    basis: 6 kVA gives 30 A single-phase, 9 kVA gives 15 A per phase on
    three-phase; the conversion back is exact for the usual subscriptions.
    """
    counter = data.get("counter") if isinstance(data, dict) else None
    counter = counter if isinstance(counter, dict) else {}
    psous = _number(counter.get("psous"))
    if psous and psous > 0:
        return psous, "psous"
    isous = _number(counter.get("isous"))
    if isous and isous > 0:
        return _round(isous * ISOUS_VOLTAGE * max(1, phase_count(data)) / 1000), "isous"
    return None


def subscribed_power(data: Any) -> int | float | None:
    detail = subscribed_power_detail(data)
    return detail[0] if detail else None
