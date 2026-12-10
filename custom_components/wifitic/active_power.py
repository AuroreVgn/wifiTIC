"""Active power measured from the energy index, over a sliding window.

The Linky sends no instantaneous active power for homes, only apparent power
(VA). Its energy indexes, though, count active energy (Wh, what is billed).
The slope of the total index over a window gives the true average active
power, and dividing it by the average apparent power over the same window
gives the power factor.

The index moves in 1 Wh steps, so a window of W seconds resolves
3600 / W watts: 30 W for the default 2 minutes. A longer window is more
precise and slower to react.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

DEFAULT_WINDOW = 120  # seconds


@dataclass(frozen=True)
class Sample:
    time: float  # seconds
    index: int  # total imported energy, Wh
    apparent_power: int | float | None  # VA


class ActivePowerWindow:
    """Feed it every teleinfo reading; read power and power factor."""

    def __init__(self, window: float = DEFAULT_WINDOW) -> None:
        self.window = window
        self._samples: deque[Sample] = deque()
        self._shape = None

    def reset(self) -> None:
        self._samples.clear()

    def add(self, time: float, index: int | None, apparent_power, shape=None) -> None:
        """Record one reading.

        shape identifies the set of tariff indexes summed into index (their
        number): if it changes, the totals are not comparable and the window
        starts again. So does a gap longer than the window, a clock going
        back, or an index going down. A reading at the same time as the
        previous one replaces it.
        """
        if index is None:
            return
        if self._samples and time == self._samples[-1].time:
            self._samples.pop()
        last = self._samples[-1] if self._samples else None
        if last is not None and (
            shape != self._shape
            or time < last.time
            or time - last.time > self.window
            or index < last.index
        ):
            self.reset()
        self._shape = shape
        self._samples.append(Sample(time, index, apparent_power))
        # Keep one sample at or before the window start so the window is full.
        while len(self._samples) > 2 and self._samples[1].time <= time - self.window:
            self._samples.popleft()

    def _span(self) -> tuple[Sample, Sample] | None:
        if len(self._samples) < 2:
            return None
        first, last = self._samples[0], self._samples[-1]
        return (first, last) if last.time - first.time >= self.window else None

    @property
    def power(self) -> int | None:
        """Average active power over the window (W), or None until it is full."""
        span = self._span()
        if span is None:
            return None
        first, last = span
        return round((last.index - first.index) * 3600 / (last.time - first.time))

    @property
    def mean_apparent_power(self) -> float | None:
        """Average apparent power (VA) over the same readings."""
        if self._span() is None:
            return None
        values = [sample.apparent_power for sample in self._samples]
        if any(value is None for value in values):
            return None
        return sum(values) / len(values)

    @property
    def power_factor(self) -> float | None:
        """Active / apparent power over the window, between 0 and 1.

        This is the true power factor, harmonics included, not cos phi. The
        1 Wh index steps can push the ratio slightly above 1 at low load:
        it is capped.
        """
        power, apparent = self.power, self.mean_apparent_power
        if power is None or apparent is None:
            return None
        if apparent <= 0:
            return None
        return round(min(1.0, max(0.0, power / apparent)), 2)
