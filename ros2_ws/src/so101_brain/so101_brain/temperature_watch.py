from __future__ import annotations


class TemperatureWatch:
    def __init__(self, limit_c: float, timeout_s: float, required: bool, start_s: float) -> None:
        self._limit_c = limit_c
        self._timeout_s = timeout_s
        self._required = required
        self._last_update_s = start_s
        self._readings: dict[str, float] = {}

    def update(self, readings: dict[str, float], now_s: float) -> None:
        self._readings = dict(readings)
        self._last_update_s = now_s

    def verdict(self, now_s: float) -> str | None:
        if self._readings:
            joint, celsius = max(self._readings.items(), key=lambda item: item[1])
            if celsius > self._limit_c:
                return f"hot_motor:{joint}:{celsius:g}"
        if self._required and now_s - self._last_update_s > self._timeout_s:
            return "temperature_silent"
        return None
